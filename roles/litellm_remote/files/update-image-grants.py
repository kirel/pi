"""Append explicit model grants only to the selected existing keys and their teams."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

import yaml

apply = sys.argv[1] == 'apply'
desired = json.load(sys.stdin)
root = Path('/opt/litellm-remote')
config = yaml.safe_load((root / 'config.yaml').read_text())
container = json.loads(subprocess.check_output(['docker', 'inspect', 'litellm-remote-proxy-1']))[0]
env = dict(e.split('=', 1) for e in container['Config']['Env'] if '=' in e)
master = config.get('general_settings', {}).get('master_key') or env['LITELLM_MASTER_KEY']
if master.startswith('os.environ/'):
    master = env[master.split('/', 1)[1]]

def api(path, body=None):
    request = urllib.request.Request('https://litellm-remote.kirelabs.org' + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'Authorization': 'Bearer ' + master, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

updates = []
teams = set()
for alias in desired['aliases']:
    matches = [k for k in api('/key/list?key_alias=' + urllib.parse.quote(alias) + '&return_full_object=true&size=100')['keys']
               if k.get('key_alias') == alias]
    assert len(matches) == 1, 'Expected exactly one existing Docker key'
    token = matches[0]['token']
    key = api('/key/info?key=' + urllib.parse.quote(token))['info']
    if key.get('team_id'):
        teams.add(key['team_id'])
    models = key['models']
    if desired.get('explicit_models') or (models and not set(models) & {'all-proxy-models', 'all-team-models'}):
        updated = models + [m for m in desired['models'] if m not in models]
        if updated != models:
            updates.append({'path': '/key/update', 'identity': {'key': token}, 'alias': alias,
                            'models': models, 'desired': updated, 'permission': key.get('object_permission')})
for team_id in sorted(teams):
    team = api('/team/info?team_id=' + urllib.parse.quote(team_id))['team_info']
    models = team['models']
    if desired.get('explicit_models') or (models and not set(models) & {'all-proxy-models', 'all-team-models'}):
        updated = models + [m for m in desired['models'] if m not in models]
        if updated != models:
            updates.append({'path': '/team/update', 'identity': {'team_id': team_id}, 'alias': team_id,
                            'models': models, 'desired': updated, 'permission': team.get('object_permission')})
backup = None
if updates and apply:
    fd, backup = tempfile.mkstemp(prefix='image-grants-before-', suffix='.json', dir=root)
    with os.fdopen(fd, 'w') as output:
        json.dump(updates, output)
    applied = []
    try:
        for update in updates:
            applied.append(update)
            api(update['path'], {**update['identity'], 'models': update['desired']})
            if update['path'] == '/key/update':
                current = api('/key/info?key=' + urllib.parse.quote(update['identity']['key']))['info']
            else:
                current = api('/team/info?team_id=' + urllib.parse.quote(update['identity']['team_id']))['team_info']
            assert current['models'] == update['desired']
            assert current.get('object_permission') == update['permission'], 'MCP permissions changed'
    except Exception:
        for update in reversed(applied):
            api(update['path'], {**update['identity'], 'models': update['models']})
        raise RuntimeError('Image grant verification failed; previous model grants restored') from None
print(json.dumps({'changed': bool(updates), 'keys_and_teams': [u['alias'] for u in updates], 'backup': backup}))
