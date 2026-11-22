"""Set only the native image model; preserve the provider, endpoint and credentials."""
import copy
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

from hermes_cli.config import load_config

apply = sys.argv[1] == 'apply'
model = sys.argv[2]
plugin = importlib.import_module('plugins.image_gen.openai')
path = Path(os.environ['HERMES_HOME']) / 'config.yaml'
before = load_config()
base, key = plugin._resolve_endpoint()
assert before['image_gen']['provider'] == 'openai'
assert base == 'https://litellm-remote.kirelabs.org/v1' and key
assert not os.environ.get('OPENAI_IMAGE_MODEL'), 'Conflicting environment override requires explicit reconciliation'
# Confirm that this agent's existing credential is authorized for the new route.
request = urllib.request.Request(base.removesuffix('/v1') + '/model/info', headers={'Authorization': 'Bearer ' + key})
with urllib.request.urlopen(request, timeout=30) as response:
    routes = json.load(response)['data']
route = next(r for r in routes if r['model_name'] == model)
assert route['litellm_params']['model'] == 'openai/' + model
assert route['litellm_params']['api_base'] == 'http://cpa:8317/v1'
changed = before['image_gen']['openai'].get('model') != model
backup = None
if changed and apply:
    fd, backup = tempfile.mkstemp(prefix='config.before-image-model-', suffix='.yaml', dir=path.parent)
    os.close(fd)
    shutil.copyfile(path, backup)
    os.chmod(backup, 0o600)
    try:
        subprocess.run(['hermes', 'config', 'set', 'image_gen.openai.model', model],
                       check=True, capture_output=True, timeout=60)
        expected = copy.deepcopy(before)
        expected['image_gen']['openai']['model'] = model
        assert load_config() == expected, 'Unexpected native config change'
        assert plugin._resolve_model()[1]['api_model'] == model
        assert plugin._resolve_endpoint() == (base, key)
        with urllib.request.urlopen('http://127.0.0.1:8642/health', timeout=8) as response:
            assert response.status == 200
    except Exception:
        shutil.copyfile(backup, path)
        raise RuntimeError('Native image config verification failed; configuration restored') from None
print(json.dumps({'changed': changed, 'model': model, 'provider': 'openai', 'base_url': base,
                  'key_present': True, 'route_authorized': True, 'backup': backup, 'restart_required': False}))
