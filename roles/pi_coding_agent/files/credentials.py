"""Install only two native personal Pi API-key records; never print values."""
import json
import os
from pathlib import Path
import sys
import tempfile

payload = json.load(sys.stdin)
assert set(payload['keys']) == {'litellm', 'litellm-remote'}
root = Path.home() / '.pi/agent'

def write_private(path, data):
    rendered = json.dumps(data, indent=2) + '\n'
    assert json.loads(rendered) == data
    if path.exists():
        fd, backup = tempfile.mkstemp(prefix=path.stem + '.before-pi-credentials-', suffix='.json', dir=root)
        with os.fdopen(fd, 'w') as f:
            f.write(path.read_text())
    fd, temporary = tempfile.mkstemp(prefix='.' + path.stem + '-', dir=root)
    with os.fdopen(fd, 'w') as f:
        f.write(rendered)
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)

auth_path = root / 'auth.json'
auth = json.loads(auth_path.read_text()) if auth_path.exists() else {}
settings_path = root / 'settings.json'
settings = json.loads(settings_path.read_text())
original_auth = json.dumps(auth, sort_keys=True)
original_settings = json.dumps(settings, sort_keys=True)
for provider, key in payload['keys'].items():
    assert key.startswith('sk-') and len(key) > 20
    auth[provider] = {'type': 'api_key', 'key': key}
    definition = settings['litellm']['providers'][provider]
    old_reference = definition.get('apiKey')
    if old_reference:
        assert old_reference == "!/usr/local/bin/op-sa read 'op://homelab/Pi Remote LiteLLM/credential'", 'Unmanaged key configuration'
        del definition['apiKey']
changed_auth = json.dumps(auth, sort_keys=True) != original_auth
changed_settings = json.dumps(settings, sort_keys=True) != original_settings
if not payload['check']:
    if changed_auth:
        write_private(auth_path, auth)
    if changed_settings:
        write_private(settings_path, settings)
print(json.dumps({'changed': changed_auth or changed_settings, 'providers': ['litellm', 'litellm-remote']}))
