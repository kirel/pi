"""Reconcile only Agentgateway's model-only key inside the remote proxy."""
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

import yaml


def main():
    desired = json.load(sys.stdin)
    config = yaml.safe_load(open('/app/config.yaml'))
    master = (config.get('general_settings', {}).get('master_key')
              or config.get('litellm_settings', {}).get('master_key')
              or os.environ['LITELLM_MASTER_KEY'])
    if master.startswith('os.environ/'):
        master = os.environ[master.split('/', 1)[1]]

    def api(path, body=None):
        request = urllib.request.Request(
            'http://127.0.0.1:4000' + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={'Authorization': 'Bearer ' + master,
                     'Content-Type': 'application/json'})
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    assert desired['key_alias'] == 'agentgateway'
    matches = [k for k in api('/key/list?key_alias=agentgateway&return_full_object=true&size=100')['keys']
               if k.get('key_alias') == 'agentgateway']
    assert len(matches) <= 1, 'Duplicate service alias'
    if not matches:
        api('/key/generate', desired)
        print('CHANGED')
        return
    # Refuse alias collisions or a different credential; never rotate/adopt it.
    digest = hashlib.sha256(desired['key'].encode()).hexdigest()
    current = api('/key/info?key=' + digest)['info']
    assert current['key_alias'] == 'agentgateway'
    if all(current.get(k) == desired[k] for k in ('models', 'allowed_routes')):
        print('OK')
        return
    api('/key/update', desired)
    print('CHANGED')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('Agentgateway key reconciliation failed: ' + type(error).__name__, file=sys.stderr)
        sys.exit(1)
