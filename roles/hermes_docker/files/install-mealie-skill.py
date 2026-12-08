"""Install exactly one deployment-selected skill and hide superseded catalog entries."""
import hashlib
import json
from pathlib import Path
import site
import sys

for root in (Path('/opt/hermes'), Path('/home/daniel/.hermes/hermes-agent')):
    for path in (root / '.venv/lib').glob('python*/site-packages'):
        site.addsitedir(str(path))
from ruamel.yaml import YAML

payload = json.load(sys.stdin)
home = Path(payload['home'])
assert str(home) in ('/opt/data', '/home/daniel/.hermes')
yaml = YAML()
yaml.preserve_quotes = True
config_path = home / 'config.yaml'
original = config_path.read_text()
config = yaml.load(original)
skills = config.setdefault('skills', {})
disabled = skills.setdefault('disabled', [])
required = ['essensplan', 'recipe-research-workflows', 'rezept-skill']
missing = [name for name in required if name not in disabled]
target = home / 'skills/mealie/SKILL.md'
content = payload['content']
changed = bool(missing) or not target.exists() or target.read_text() != content
if payload['apply'] and changed:
    assert config_path.read_text() == original, 'Concurrent config change'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    if missing:
        disabled.extend(missing)
        yaml.dump(config, config_path)
print(json.dumps({'changed': changed, 'applied': payload['apply'],
                  'skill_sha256': hashlib.sha256(content.encode()).hexdigest()}))
