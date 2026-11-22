"""Add one local stdio server and family grant; preserve the running gateway."""
import copy
import datetime
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import yaml


class Docker(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect('/var/run/docker.sock')


def docker(method, path, body=None):
    conn = Docker('localhost', timeout=60)
    conn.request(method, path, json.dumps(body) if body is not None else None,
                 {'Content-Type': 'application/json'})
    response = conn.getresponse()
    raw = response.read()
    if response.status >= 300:
        raise RuntimeError('Docker HTTP ' + str(response.status))
    return json.loads(raw) if raw else None


def main():
    desired = json.load(sys.stdin)
    apply = desired['apply']
    name = 'litellm-proxy-container'
    old = docker('GET', '/containers/' + name + '/json')
    path = Path(desired.get('config_root', '/home/nuc/config')) / 'litellm/config.yaml'
    original = path.read_bytes()
    config = yaml.safe_load(original)
    updated = copy.deepcopy(config)
    updated['mcp_servers']['mealie'] = desired['server']
    # DIYFPV intentionally belongs to every capability group.
    groups = updated['mcp_servers']['diyfpv']['access_groups']
    if 'recipes' not in groups:
        groups.append('recipes')
    image = docker('GET', '/images/' + desired['image'] + '/json')['Id']
    container = copy.deepcopy(old['Config'])
    env = dict(entry.split('=', 1) for entry in container['Env'])
    allow = env.get('LITELLM_MCP_STDIO_EXTRA_COMMANDS', '').split(',')
    if 'mealie-mcp-server' not in allow:
        allow.append('mealie-mcp-server')
    env['LITELLM_MCP_STDIO_EXTRA_COMMANDS'] = ','.join(allow)
    container['Env'] = [k + '=' + v for k, v in env.items()]
    container['Image'] = image
    changed = updated != config or image != old['Image'] or container['Env'] != old['Config']['Env']
    master = config.get('general_settings', {}).get('master_key') or env['LITELLM_MASTER_KEY']
    if master.startswith('os.environ/'):
        master = env[master.split('/', 1)[1]]
    def api(p, data=None):
        req = urllib.request.Request('https://litellm.kirelabs.org' + p,
            data=json.dumps(data).encode() if data is not None else None,
            headers={'Authorization': 'Bearer ' + master, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    grants, teams = [], set()
    for alias in desired['aliases']:
        keys = api('/key/list?key_alias=' + alias + '&return_full_object=true&size=100')['keys']
        matches = [k for k in keys if k.get('key_alias') == alias]
        assert len(matches) == 1
        k = matches[0]
        teams.add(k['team_id'])
        grants.append(('/key/update', {'key': k['token']}, k['object_permission']))
    for team in teams:
        info = api('/team/info?team_id=' + urllib.parse.quote(team))['team_info']
        grants.append(('/team/update', {'team_id': team}, info['object_permission']))
    grants.sort(key=lambda item: item[0] != "/team/update")
    changed_grants = []
    for endpoint, identity, permission in grants:
        if 'recipes' not in (permission.get('mcp_access_groups') or []):
            changed_grants.append((endpoint, identity, permission))
    if not apply:
        print(json.dumps({'changed': changed or bool(changed_grants), 'gateway_recreate': changed,
                          'grant_updates': len(changed_grants)}))
        return
    os.umask(0o077)
    backup = path.parent / ('before-mealie-' + datetime.datetime.now().strftime('%Y%m%dT%H%M%S'))
    if changed or changed_grants:
        backup.mkdir(mode=0o700)
        (backup / 'config.yaml').write_bytes(original)
        (backup / 'container.json').write_text(json.dumps(old))
        (backup / 'grants.json').write_text(json.dumps(changed_grants))
    if changed:
        assert path.read_bytes() == original, 'Concurrent config change'
        path.write_text(yaml.safe_dump(updated, sort_keys=False))
        container['HostConfig'] = old['HostConfig']
        container['NetworkingConfig'] = {'EndpointsConfig': {}}
        for network, endpoint in old['NetworkSettings']['Networks'].items():
            container['NetworkingConfig']['EndpointsConfig'][network] = {
                'IPAMConfig': endpoint.get('IPAMConfig'),
                'Aliases': [a for a in (endpoint.get('Aliases') or []) if a not in (old['Id'], old['Id'][:12])]}
        rollback = 'litellm-before-mealie-' + backup.name.removeprefix('before-mealie-').lower()
        docker('POST', '/containers/' + name + '/stop?t=30')
        docker('POST', '/containers/' + name + '/rename?name=' + rollback)
        try:
            docker('POST', '/containers/create?name=' + name, container)
            docker('POST', '/containers/' + name + '/start')
            for _ in range(36):
                try:
                    with urllib.request.urlopen('https://litellm.kirelabs.org/health/readiness', timeout=5) as r:
                        if r.status == 200:
                            break
                except Exception:
                    pass
                time.sleep(5)
            else:
                raise RuntimeError('Gateway not ready')
        except Exception:
            subprocess.run(['docker', 'rm', '-f', name], capture_output=True)
            path.write_bytes(original)
            docker('POST', '/containers/' + rollback + '/rename?name=' + name)
            docker('POST', '/containers/' + name + '/start')
            raise
    for endpoint, identity, permission in changed_grants:
        permission = copy.deepcopy(permission)
        permission['mcp_access_groups'] = (permission.get('mcp_access_groups') or []) + ['recipes']
        api(endpoint, {**identity, 'object_permission': permission})
    print(json.dumps({'changed': changed or bool(changed_grants), 'gateway_recreated': changed,
                      'grant_updates': len(changed_grants), 'backup': str(backup) if changed or changed_grants else None}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        body = error.read().decode(errors='replace').lower() if hasattr(error, 'read') else ''
        markers = [v for v in ['admin', 'team', 'permission', 'access group', 'mcp', 'recipes', 'not allowed', 'not found', 'invalid', 'model', 'budget', 'forbidden', 'user', 'master', 'role', 'object_permission_id'] if v in body]
        print(json.dumps({'changed': False, 'error': type(error).__name__, 'status': getattr(error, 'code', None), 'endpoint': urllib.parse.urlsplit(getattr(error, 'url', '')).path, 'markers': markers}))
        sys.exit(1)
