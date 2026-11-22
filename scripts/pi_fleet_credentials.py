"""Resolve 1Password on AI Lab only, then deliver native keys over existing SSH."""
import json
import secrets
import shlex
import subprocess
import sys


def main():
    cfg = json.load(sys.stdin)

    def run(args, data=None):
        p = subprocess.run(args, input=json.dumps(data) if data is not None else None,
                           text=True, capture_output=True, check=True, timeout=180)
        return json.loads(p.stdout)

    def ssh(destination, command, data):
        return run(['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', destination, command], data)

    keys = {}
    results = {}
    items = run(['/usr/local/bin/op-sa', 'item', 'list', '--vault', 'homelab', '--format', 'json'])
    for provider, site in cfg['sites'].items():
        command = 'sudo -n docker exec -i ' + shlex.quote(site['container']) + ' python -c ' + shlex.quote(cfg['backend'])
        request = {'desired': site['desired'], 'action': 'inspect'}
        inspection = ssh(site['destination'], command, request)
        title = site['title']
        matches = [x for x in items if x['title'] == title]
        assert len(matches) <= 1
        assert matches or not inspection['exists'], 'Existing gateway key missing vault credential'
        if not matches:
            if cfg['check']:
                results[provider] = {'changed': True, 'missing_vault_item': True}
                continue
            key = 'sk-' + secrets.token_urlsafe(36)
            item = {'title': title, 'category': 'API_CREDENTIAL', 'fields': [
                {'id': 'credential', 'label': 'credential', 'type': 'CONCEALED', 'value': key},
                {'id': 'hostname', 'label': 'hostname', 'type': 'STRING', 'value': site['url']},
                {'id': 'username', 'label': 'username', 'type': 'STRING', 'value': site['desired']['user_id']}]}
            run(['/usr/local/bin/op-sa', 'item', 'create', '--vault', 'homelab', '--format', 'json'], item)
        else:
            item = run(['/usr/local/bin/op-sa', 'item', 'get', matches[0]['id'], '--vault', 'homelab', '--format', 'json'])
            fields = {f['id']: f.get('value') for f in item['fields']}
            assert fields['hostname'] == site['url'] and fields['username'] == site['desired']['user_id']
            key = fields['credential']
        keys[provider] = key
        if cfg['check']:
            results[provider] = {'changed': inspection['needs_update']}
        else:
            results[provider] = ssh(site['destination'], command, {**request, 'action': 'apply', 'key': key})
    hosts = {}
    if len(keys) == 2:
        payload = {'keys': keys, 'check': cfg['check']}
        for name, destination in cfg['clients'].items():
            if name == 'ailab-ubuntu':
                hosts[name] = run(['python3', '-c', cfg['installer']], payload)
            else:
                command = 'sudo -n -u daniel python3 -c ' + shlex.quote(cfg['installer'])
                hosts[name] = ssh(destination, command, payload)
    changed = any(r['changed'] for r in [*results.values(), *hosts.values()])
    print(json.dumps({'changed': changed, 'gateways': results, 'clients': hosts}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
