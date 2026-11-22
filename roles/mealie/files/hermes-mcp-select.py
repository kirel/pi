"""Append one server selection, retaining all personal Hermes settings."""
import os
from pathlib import Path
import shutil
from ruamel.yaml import YAML

root = Path(os.environ.get('HERMES_HOME', '/home/hermes/.hermes'))
path = root / 'config.yaml'
yaml = YAML()
yaml.preserve_quotes = True
config = yaml.load(path)
server = config['mcp_servers']['litellm_local']
assert server['url'].rstrip('/') == 'https://litellm.kirelabs.org/mcp'
header = server.setdefault('headers', {})
selection = header.get('x-mcp-servers', '').split(',')
assert selection and selection != [''], 'Do not narrow an unfiltered gateway'
if 'mealie' not in selection:
    backup = root / 'config.before-mealie-mcp.yaml'
    if not backup.exists():
        shutil.copy2(path, backup)
        backup.chmod(0o600)
    header['x-mcp-servers'] = ','.join(selection + ['mealie'])
    yaml.dump(config, path)
    print('MEALIE_SELECTION_ADDED')
else:
    print('MEALIE_SELECTION_OK')
