"""Run on AI Lab: keep the personal key in 1Password, configure native Pi lookup."""
import json
import os
from pathlib import Path
import secrets
import shlex
import subprocess
import sys
import tempfile


def main():
    config = json.load(sys.stdin)
    title = config['title']
    desired = config['desired']

    def run(args, payload=None):
        result = subprocess.run(args, input=payload, text=True, capture_output=True, check=True)
        return json.loads(result.stdout)

    def backend(action, key=None):
        command = 'sudo -n docker exec -i litellm-remote-proxy-1 python -c ' + shlex.quote(config['backend'])
        return run(['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                    config['destination'], command], json.dumps({'action': action, 'desired': desired, 'key': key}))

    inspection = backend('inspect')
    existing = inspection['exists']
    items = run(['/usr/local/bin/op-sa', 'item', 'list', '--vault', 'homelab', '--format', 'json'])
    matches = [x for x in items if x['title'] == title]
    assert len(matches) <= 1, 'Duplicate vault item'
    assert matches or not existing, 'Existing remote key without its vault credential requires review'
    if config['check']:
        settings = json.loads((Path.home() / '.pi/agent/settings.json').read_text())
        provider = settings['litellm']['providers']['litellm-remote']
        expected = '!/usr/local/bin/op-sa read ' + shlex.quote(config['reference'])
        print(json.dumps({'changed': inspection['needs_update'] or not matches or provider.get('apiKey') != expected,
                          'check': True}))
        return
    if matches:
        item = run(['/usr/local/bin/op-sa', 'item', 'get', matches[0]['id'], '--vault', 'homelab', '--format', 'json'])
        fields = {f['id']: f.get('value') for f in item['fields']}
        assert fields.get('hostname') == 'https://litellm-remote.kirelabs.org', 'Vault endpoint mismatch'
        assert fields.get('username') == desired['user_id'], 'Vault owner mismatch'
        key = next(f['value'] for f in item['fields'] if f['id'] == 'credential')
    else:
        key = 'sk-' + secrets.token_urlsafe(36)
        item = {'title': title, 'category': 'API_CREDENTIAL',
                'fields': [{'id': 'credential', 'label': 'credential', 'type': 'CONCEALED', 'value': key},
                           {'id': 'hostname', 'label': 'hostname', 'type': 'STRING', 'value': 'https://litellm-remote.kirelabs.org'},
                           {'id': 'username', 'label': 'username', 'type': 'STRING', 'value': desired['user_id']}]}
        # Store before provisioning: a failed API operation can retry without rotating the key.
        item = run(['/usr/local/bin/op-sa', 'item', 'create', '--vault', 'homelab', '--format', 'json'], json.dumps(item))
    result = backend('apply', key)
    path = Path.home() / '.pi/agent/settings.json'
    original = path.read_text()
    settings = json.loads(original)
    provider = settings['litellm']['providers']['litellm-remote']
    assert provider['baseUrl'] == 'https://litellm-remote.kirelabs.org'
    credential = '!/usr/local/bin/op-sa read ' + shlex.quote(config['reference'])
    if provider.get('apiKey') != credential:
        assert not provider.get('apiKey'), 'Existing configured credential needs review'
        provider['apiKey'] = credential
        fd, backup = tempfile.mkstemp(prefix='settings.before-pi-key-', suffix='.json', dir=path.parent)
        with os.fdopen(fd, 'w') as f:
            f.write(original)
        fd, temporary = tempfile.mkstemp(prefix='.settings-', dir=path.parent)
        with os.fdopen(fd, 'w') as f:
            json.dump(settings, f, indent=2)
            f.write('\n')
        os.chmod(temporary, path.stat().st_mode & 0o777)
        os.replace(temporary, path)
        result['changed'] = True
    result['item_reference'] = config['reference']
    print(json.dumps(result))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'error_type': type(error).__name__}), file=sys.stderr)
        sys.exit(1)
