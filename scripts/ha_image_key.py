"""Resolve/store the dedicated HA image key in 1Password on AI Lab only."""
import json
import secrets
import shlex
import subprocess
import sys

TITLE = 'Home Assistant GPT Image Remote'
REFERENCE = 'op://homelab/Home Assistant GPT Image Remote/credential'
ALIAS = 'homeassistant-gpt-image'


def main():
    cfg = json.load(sys.stdin)

    def run(args, payload=None):
        p = subprocess.run(args, input=json.dumps(payload) if payload is not None else None,
                           text=True, capture_output=True, check=True, timeout=180)
        return json.loads(p.stdout)

    desired = {'key_alias': ALIAS, **cfg['manifest']['keys'][ALIAS]}
    team = {'team_id': ALIAS, **cfg['manifest']['teams'][ALIAS]}

    def backend(action, key=None):
        cmd = 'sudo -n docker exec -i litellm-remote-proxy-1 python -c ' + shlex.quote(cfg['backend'])
        return run(['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                    cfg['destination'], cmd],
                   {'action': action, 'desired': desired, 'team': team, 'key': key})

    inspection = backend('inspect')
    items = run(['/usr/local/bin/op-sa', 'item', 'list', '--vault', 'homelab', '--format', 'json'])
    matches = [x for x in items if x['title'] == TITLE]
    assert len(matches) <= 1, 'Duplicate vault item'
    assert matches or not inspection['key_exists'], 'Existing key missing vault credential'
    if cfg['check']:
        print(json.dumps({**inspection, 'changed': inspection['changed'] or not matches, 'check': True}))
        return
    if matches:
        p = subprocess.run(['/usr/local/bin/op-sa', 'read', REFERENCE],
                           text=True, capture_output=True, check=True, timeout=30)
        key = p.stdout.strip()
    else:
        key = 'sk-' + secrets.token_urlsafe(36)
        run(['/usr/local/bin/op-sa', 'item', 'create', '--vault', 'homelab', '--format', 'json'],
            {'title': TITLE, 'category': 'API_CREDENTIAL', 'fields': [
                {'id': 'credential', 'label': 'credential', 'type': 'CONCEALED', 'value': key},
                {'id': 'hostname', 'label': 'hostname', 'type': 'STRING',
                 'value': 'https://litellm-remote.kirelabs.org/v1'},
                {'id': 'username', 'label': 'username', 'type': 'STRING', 'value': ALIAS}]})
    result = backend('apply', key)
    result['reference'] = REFERENCE
    print(json.dumps(result))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
