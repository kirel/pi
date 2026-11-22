#!/usr/bin/env python3
"""Register an explicit Docker environment through Dockhand's authenticated API."""
import http.cookiejar
import json
import pathlib
import sys
import urllib.request

root, base, name, host = sys.argv[1:]
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def api(path, method='GET', body=None):
    request = urllib.request.Request(base + '/api' + path, method=method,
        headers={'Content-Type': 'application/json', 'Origin': base},
        data=json.dumps(body).encode() if body is not None else None)
    with opener.open(request, timeout=30) as response:
        return json.load(response)
try:
    api('/auth/login', 'POST', {'username': 'ansible-recovery', 'password':
        (pathlib.Path(root) / 'secrets/dockhand-recovery-password').read_text()})
    desired = dict(name=name, host=host, port=2375, protocol='http', connectionType='direct')
    existing = next((e for e in api('/environments') if e['name'] == name), None)
    if existing is None:
        existing = api('/environments', 'POST', desired)
        print('ENVIRONMENT_CREATED')
    else:
        assert all(existing.get(k) == v for k, v in desired.items()), 'Existing environment differs'
        print('ENVIRONMENT_OK')
    print('Environment ID:', existing['id'])
    api('/auth/logout', 'POST', {})
except Exception as error:
    print('Dockhand environment reconciliation failed: ' + type(error).__name__, file=sys.stderr)
    sys.exit(1)
