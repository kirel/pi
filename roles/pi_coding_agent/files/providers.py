"""Preserve all personal state; manage only the two named gateway definitions."""
import json
import os
from pathlib import Path
import tempfile
import sys

path = Path.home() / '.pi/agent/settings.json'
original = path.read_text() if path.exists() else '{}'
settings = json.loads(original)
providers = settings.setdefault('litellm', {}).setdefault('providers', {})
desired = json.load(sys.stdin)
assert set(desired) == {'litellm', 'litellm-remote'}
for name, url in desired.items():
    assert url.startswith('https://')
    provider = providers.setdefault(name, {})
    assert provider.get('baseUrl', url).rstrip('/') in (url, url + '/v1'), 'Existing gateway needs review'
    provider['baseUrl'] = url
    provider['enableOAuth'] = True
if settings == json.loads(original):
    print('OK')
else:
    rendered = json.dumps(settings, indent=2) + '\n'
    assert json.loads(rendered) == settings
    if sys.argv[1] == 'check':
        print('CHANGED')
        sys.exit(0)
    if path.exists():
        fd, backup = tempfile.mkstemp(prefix='settings.before-pi-fleet-', suffix='.json', dir=path.parent)
        with os.fdopen(fd, 'w') as f:
            f.write(original)
    fd, temporary = tempfile.mkstemp(prefix='.settings-', dir=path.parent)
    with os.fdopen(fd, 'w') as f:
        f.write(rendered)
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)
    print('CHANGED')
