"""Scoped remote key API operations; secrets enter stdin and never leave stdout."""
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

import yaml


def main():
    request = json.load(sys.stdin)
    desired = request['desired']
    assert desired['key_alias'] in ('pi-remote', 'pi-local')
    alias = desired['key_alias']
    config = yaml.safe_load(open('/app/config.yaml'))
    master = config.get('general_settings', {}).get('master_key') or os.environ['LITELLM_MASTER_KEY']
    if master.startswith('os.environ/'):
        master = os.environ[master.split('/', 1)[1]]

    def api(path, body=None, token=master):
        req = urllib.request.Request('http://127.0.0.1:4000' + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=90) as response:
            return json.load(response)

    matches = [x for x in api('/key/list?key_alias=' + alias + '&return_full_object=true&size=100')['keys']
               if x.get('key_alias') == alias]
    assert len(matches) <= 1, 'Duplicate alias'
    owner = api('/key/list?key_alias=hermes&return_full_object=true&size=100')['keys']
    assert any(x.get('key_alias') == 'hermes' and x.get('user_id') == desired['user_id']
               and x.get('team_id') == desired['team_id'] for x in owner), 'Owner/team mismatch'
    if request['action'] == 'inspect':
        print(json.dumps({'exists': bool(matches),
                          'needs_update': not matches or any(matches[0].get(k) != v for k, v in desired.items())}))
        return
    key = request['key']
    changed = False
    if not matches:
        api('/key/generate', {**desired, 'key': key})
        changed = True
    else:
        current = api('/key/info?key=' + hashlib.sha256(key.encode()).hexdigest())['info']
        assert current['key_alias'] == alias, 'Credential collision'
        assert current['user_id'] == desired['user_id'] and current['team_id'] == desired['team_id']
        if any(current.get(k) != v for k, v in desired.items()):
            # Private metadata-only rollback record; credential and OAuth state excluded.
            import tempfile
            fd, _ = tempfile.mkstemp(prefix='pi-key-before-', suffix='.json', dir='/tmp')
            with os.fdopen(fd, 'w') as f:
                json.dump({k: current.get(k) for k in desired}, f)
            api('/key/update', {**desired, 'key': key})
            changed = True
    catalog = api('/v1/models', token=key)
    assert catalog.get('data'), 'Empty catalog'
    denied = {}
    for path in ['/key/list', '/mcp/']:
        try:
            api(path, token=key)
        except urllib.error.HTTPError as e:
            denied[path] = e.code
        assert denied.get(path) in (401, 403), 'Unexpected route authority'
    print(json.dumps({'changed': changed, 'catalog_count': len(catalog['data']), 'denied': denied}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
