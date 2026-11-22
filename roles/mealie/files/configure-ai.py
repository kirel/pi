"""Reconcile Mealie's native group provider; inputs and secrets stay private."""
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request


def main():
    config = json.load(sys.stdin)
    def api(path, data=None, token=None, method=None):
        headers = {}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        if isinstance(data, dict):
            data = json.dumps(data).encode()
            headers['Content-Type'] = 'application/json'
        elif data is not None:
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
        request = urllib.request.Request(config['base'] + path, data=data, headers=headers, method=method)
        with urllib.request.urlopen(request, timeout=330) as response:
            return json.load(response)
    password = (Path(config['root']) / 'recovery-password').read_text().strip()
    token = api('/api/auth/token', urllib.parse.urlencode(
        {'username': 'recovery-admin@example.com', 'password': password}).encode())['access_token']
    path = '/api/groups/ai-providers'
    settings = api(path + '/settings', token=token)
    desired = config['provider']
    matches = [p for p in settings['providers'] if p['name'] == desired['name']]
    assert len(matches) <= 1, 'Duplicate managed provider'
    changed = not matches
    provider_id = matches[0]['id'] if matches else None
    if provider_id:
        current = api(path + '/providers/' + provider_id, token=token)
        changed = any(current.get(k) != v for k, v in desired.items() if k != 'apiKey')
    changed = changed or settings['defaultProviderId'] != provider_id
    changed = changed or (config.get('images', False) and settings['imageProviderId'] != provider_id)
    if not config['check']:
        if provider_id:
            api(path + '/providers/' + provider_id, desired, token, 'PUT')
        else:
            provider_id = api(path + '/providers', desired, token)['id']
        selection = {k: settings[k] for k in ['defaultProviderId', 'imageProviderId', 'audioProviderId']}
        selection['defaultProviderId'] = provider_id
        if config.get('images'):
            changed = changed or selection['imageProviderId'] != provider_id
            selection['imageProviderId'] = provider_id
        api(path + '/settings', selection, token, 'PUT')
        saved = api(path + '/settings', token=token)
        assert saved['aiEnabled'] and saved['defaultProviderId'] == provider_id
    print(json.dumps({'changed': changed, 'check': config['check'], 'model': desired['model']}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('Native AI configuration failed: ' + type(error).__name__, file=sys.stderr)
        sys.exit(1)
