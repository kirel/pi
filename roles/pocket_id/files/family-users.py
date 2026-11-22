#!/usr/bin/env python3
"""Reconcile declared identity groups exactly; preserve accounts, passkeys and unrelated groups."""
import json
import os
import tempfile
from pathlib import Path
import sys
import urllib.request

root, base = sys.argv[1:3]
check = "--check" in sys.argv[3:]
key = (Path(root) / 'secrets/automation-key').read_text().strip()
payload = json.load(sys.stdin)
desired = payload['users']
group_members = payload['groups']
assert all(set(members) <= set(desired) for members in group_members.values())
assert group_members.get('admins'), 'Admin recovery group must not be empty'


def api(method, path, data=None):
    req = urllib.request.Request(
        base + '/api' + path, method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={'X-API-KEY': key, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=20) as response:
        body = response.read()
        return json.loads(body) if body else None


try:
    changed = False
    users = api('GET', '/users?limit=100')['data']
    for username, fields in desired.items():
        matches = [u for u in users if u['username'] == username or u['id'] == fields['id']]
        if not matches:
            user = dict(fields, username=username) if check else api('POST', '/users', dict(fields, username=username, isAdmin=False))
            assert user['id'] == fields['id'], 'Unexpected Pocket ID subject'
            users.append(user)
            changed = True
        else:
            assert len(matches) == 1 and matches[0]['id'] == fields['id'], 'Identity mismatch'
            assert (matches[0].get('email') or '').lower() == fields['email'].lower(), 'Email mismatch'
    groups = api('GET', '/user-groups?limit=100')['data']
    assert len(users) < 100 and len(groups) < 100, 'Pagination needs review'
    changes = []
    for name, names in group_members.items():
        group = next((g for g in groups if g['name'] == name), None)
        if group is None:
            if check:
                changed = True
                continue
            group = api('POST', '/user-groups', {'name': name, 'friendlyName': name})
            changed = True
        detail = api('GET', '/user-groups/' + group['id'])
        current = {u['id'] for u in detail.get('users', [])}
        members = {desired[n]['id'] for n in names}
        if current != members:
            changes.append({'id': group['id'], 'before': sorted(current), 'after': sorted(members)})
    if changes:
        changed = True
        if not check:
            fd, backup = tempfile.mkstemp(prefix='groups-before-', suffix='.json', dir=root)
            with os.fdopen(fd, 'w') as output:
                json.dump(changes, output)
            applied = []
            try:
                for change in changes:
                    path = '/user-groups/' + change['id']
                    before = {u['id'] for u in api('GET', path).get('users', [])}
                    assert before == set(change['before']), 'Concurrent group change'
                    applied.append(change)
                    api('PUT', path + '/users', {'userIds': change['after']})
                    assert {u['id'] for u in api('GET', path).get('users', [])} == set(change['after'])
            except Exception:
                for change in reversed(applied):
                    api('PUT', '/user-groups/' + change['id'] + '/users', {'userIds': change['before']})
                raise
    print('FAMILY_CHANGED' if changed else 'FAMILY_OK')
except Exception as error:
    print('Family identity reconciliation failed: ' + type(error).__name__, file=sys.stderr)
    sys.exit(1)
