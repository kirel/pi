#!/usr/bin/env python3
"""Run as root on Dashserv. Read-only; output allowlists, routes and container identity."""
import json
from pathlib import Path
import subprocess
import urllib.parse
import urllib.request
import yaml

root = Path('/opt/litellm-remote')
config = yaml.safe_load((root / 'config.yaml').read_text())
d = json.loads(subprocess.check_output(['docker', 'inspect', 'litellm-remote-proxy-1']))[0]
env = dict(e.split('=', 1) for e in d['Config']['Env'] if '=' in e)
master = config.get('general_settings', {}).get('master_key') or env['LITELLM_MASTER_KEY']
if master.startswith('os.environ/'):
    master = env[master.split('/', 1)[1]]


def api(path):
    req = urllib.request.Request('https://litellm-remote.kirelabs.org' + path,
                                 headers={'Authorization': 'Bearer ' + master})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


keys = api('/key/list?return_full_object=true&size=100')
assert keys.get('total_count', len(keys['keys'])) < 100
teams = api('/team/list')
info = api('/model/info')
claude = ['claude-fable-5-2', 'claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-opus-5-5']
routes = [{'name': m['model_name'], 'upstream': m['litellm_params']['model'],
           'base': m['litellm_params'].get('api_base')}
          for m in info['data']]
assert not any(m['name'] in claude for m in routes), 'Claude must remain unexposed pending login and ACL isolation'
containers = json.loads(subprocess.check_output(['docker', 'inspect', *subprocess.check_output(['docker', 'ps', '-q']).decode().split()]))
users = api('/user/list?page=1&page_size=100')['users']
print(json.dumps({
    'keys': [{f: k.get(f) for f in ('key_alias', 'team_id', 'models', 'aliases', 'blocked')} for k in keys['keys']],
    'teams': [{f: t.get(f) for f in ('team_id', 'team_alias', 'models', 'blocked')} for t in teams],
    'users': [{f: u.get(f) for f in ('user_role', 'models', 'teams')} for u in users],
    'routes': routes, 'router': config.get('router_settings'),
    'cpa_catalog': yaml.safe_load((root / 'cpa-config.yaml').read_text()).get('models'),
    'containers': {d['Name']: {'id': d['Id'], 'image': d['Image'], 'started': d['State']['StartedAt']} for d in containers},
}, indent=2))
