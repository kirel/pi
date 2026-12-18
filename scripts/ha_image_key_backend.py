"""Scoped Remote key/team provisioning. All credentials stay in process/stdin."""
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

import yaml

ALIAS = 'homeassistant-gpt-image'


def main():
    cfg = json.load(sys.stdin)
    desired, team = cfg['desired'], cfg['team']
    assert desired['key_alias'] == desired['team_id'] == team['team_id'] == ALIAS
    assert desired['models'] == team['models'] == ['gpt-image-2.6-sunburst']
    assert not desired['object_permission']['mcp_access_groups']
    assert not team['object_permission']['mcp_servers']
    config = yaml.safe_load(open('/app/config.yaml'))
    master = config.get('general_settings', {}).get('master_key') or os.environ['LITELLM_MASTER_KEY']
    if master.startswith('os.environ/'):
        master = os.environ[master.split('/', 1)[1]]

    def api(path, body=None, token=master):
        req = urllib.request.Request('http://127.0.0.1:4000' + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.load(response)

    def differs(current, wanted):
        for field, value in wanted.items():
            if field == 'object_permission':
                if any((current.get(field) or {}).get(k) not in (v, None if not v else v)
                       for k, v in value.items()):
                    return True
            elif current.get(field) != value:
                return True
        return False

    matches = [k for k in api('/key/list?key_alias=' + ALIAS + '&return_full_object=true&size=100')['keys']
               if k.get('key_alias') == ALIAS]
    assert len(matches) <= 1, 'Duplicate alias'
    teams = [t for t in api('/team/list') if t.get('team_id') == ALIAS]
    assert len(teams) <= 1, 'Duplicate team'
    changed = not matches or not teams or differs(matches[0], desired) or differs(teams[0], team)
    if cfg['action'] == 'inspect':
        print(json.dumps({'changed': changed, 'key_exists': bool(matches), 'team_exists': bool(teams)}))
        return
    key = cfg['key']
    if not teams:
        api('/team/new', {**team, 'team_alias': 'Home Assistant GPT Image'})
    elif differs(teams[0], team):
        api('/team/update', team)
    if not matches:
        api('/key/generate', {**desired, 'key': key})
    else:
        info = api('/key/info?key=' + hashlib.sha256(key.encode()).hexdigest())['info']
        assert info['key_alias'] == ALIAS and info['team_id'] == ALIAS, 'Credential identity mismatch'
        if differs(info, desired):
            api('/key/update', {**desired, 'key': key})
    info = api('/key/info', token=key)['info']
    team_info = api('/team/info?team_id=' + ALIAS)['team_info']
    assert not differs(info, desired), 'Key verification failed'
    assert not differs(team_info, team), 'Team verification failed'
    catalog = api('/model/info', token=key)['data']
    names = sorted({m['model_name'] for m in catalog})
    assert names == desired['models'], 'Model visibility mismatch'
    visible = sorted({m['id'] for m in api('/v1/models', token=key)['data']})
    assert visible == desired['models'], 'Model catalog mismatch'
    denied = {}
    for path in ['/key/list', '/mcp/', '/team/list']:
        try:
            api(path, token=key)
        except urllib.error.HTTPError as error:
            denied[path] = error.code
        assert denied.get(path) in (401, 403), 'Unexpected extra authority'
    print(json.dumps({'changed': changed, 'models': names, 'key_and_team_verified': True,
                      'allowed_routes': info['allowed_routes'], 'mcp_groups': [], 'denied': denied}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
