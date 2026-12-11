"""Scoped CPA/image-route transaction; credentials stay on the runtime host."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

import yaml

root = Path('/opt/litellm-remote')
os.chdir(root)
apply = sys.argv[1] == 'apply'
desired = json.load(sys.stdin)

def run(args):
    return subprocess.check_output(args, stderr=subprocess.PIPE, timeout=300)

def inspect(service):
    return json.loads(run(['docker', 'inspect', 'litellm-remote-' + service + '-1']))[0]

def write(path, data):
    fd, temporary = tempfile.mkstemp(prefix='.image-models-', dir=root)
    try:
        with os.fdopen(fd, 'w') as output:
            os.fchmod(output.fileno(), path.stat().st_mode & 0o777)
            output.write(data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

def up(service, image):
    fd, override = tempfile.mkstemp(prefix='.image-pin-', suffix='.json', dir=root)
    try:
        with os.fdopen(fd, 'w') as output:
            json.dump({'services': {service: {'image': image}}}, output)
        cmd = ['docker', 'compose', '-f', 'compose.json', '-f', 'dns.override.yml', '-f', override]
        run(cmd + ['config', '--quiet'])
        run(cmd + ['up', '-d', '--no-deps', '--pull', 'never', '--no-build', '--force-recreate', service])
    finally:
        os.unlink(override)

def wait_for(probe):
    for attempt in range(36):
        try:
            return probe()
        except Exception:
            if attempt == 35:
                raise
            time.sleep(3)

def cpa_models():
    cfg = yaml.safe_load((root / 'cpa-config.yaml').read_text())
    networks = inspect('cpa')['NetworkSettings']['Networks']
    ip = next(iter(networks.values()))['IPAddress']
    req = urllib.request.Request('http://' + ip + ':8317/v1/models',
                                 headers={'Authorization': 'Bearer ' + cfg['api-keys'][0]})
    with urllib.request.urlopen(req, timeout=8) as response:
        ids = [m['id'] for m in json.load(response)['data']]
    if desired.get('require_catalog', True):
        assert all(m['litellm_params']['model'].split('/', 1)[1] in ids for m in desired['models'])
    return sorted(m for m in ids if m.startswith('gpt-image'))

def proxy_ready():
    with urllib.request.urlopen('https://litellm-remote.kirelabs.org/health/readiness', timeout=8) as response:
        assert response.status == 200

compose_path = root / 'compose.json'
config_path = root / 'config.yaml'
compose = json.loads(compose_path.read_text())
desired.setdefault('image', compose['services']['cpa']['image'])
cpa_config_path = root / 'cpa-config.yaml'
cpa_original = cpa_config_path.read_text()
cpa_config = yaml.safe_load(cpa_original)
catalog_changed = 'catalog_url' in desired and cpa_config.get('models', {}).get('catalog', '') != desired['catalog_url']
if catalog_changed:
    if desired['catalog_url']:
        cpa_config.setdefault('models', {})['catalog'] = desired['catalog_url']
    else:
        cpa_config.get('models', {}).pop('catalog', None)
config = yaml.safe_load(config_path.read_text())
before = {s: inspect(s) for s in ('cpa', 'proxy', 'postgres', 'redis', 'caddy')}
image_changed = compose['services']['cpa']['image'] != desired['image'] or before['cpa']['Config']['Image'] != desired['image']
changed_models = []
for model in desired['models']:
    # Retain the remote instance's existing credential and connection parameters.
    old_name = desired.get('template_model') or model['model_name'].replace('2.6', '2.5')
    old = next(m for m in config['model_list'] if m['model_name'] == old_name)
    new = copy.deepcopy(old)
    new['model_name'] = model['model_name']
    new['litellm_params']['model'] = model['litellm_params']['model']
    new['model_info'] = copy.deepcopy(model['model_info'])
    existing = next((m for m in config['model_list'] if m['model_name'] == new['model_name']), None)
    if existing != new:
        assert existing is None, 'Refuse to replace a divergent existing route'
        config['model_list'].append(new)
        changed_models.append(new['model_name'])
compose['services']['cpa']['image'] = desired['image']
result = {'changed': image_changed or catalog_changed or bool(changed_models), 'image': desired['image'], 'added_routes': changed_models}
if not apply:
    print(json.dumps(result))
    sys.exit(0)
backup = None
if result['changed']:
    backup = Path(tempfile.mkdtemp(prefix='image-models-backup-', dir=root))
    backup.chmod(0o700)
    if image_changed:
        auth_mount = next(m for m in before['cpa']['Mounts'] if m['Destination'] == '/root/.cli-proxy-api')
        shutil.copytree(auth_mount['Source'], backup / 'auth-state', symlinks=True)
        (backup / 'auth-state').chmod(0o700)
    for path in (compose_path, config_path, cpa_config_path):
        shutil.copy2(path, backup / path.name)
        (backup / path.name).chmod(0o600)
try:
    if catalog_changed:
        # Preserve the bind-mounted inode; CPA watches and reloads this file.
        cpa_config_path.write_text(yaml.safe_dump(cpa_config, sort_keys=False))
    if image_changed:
        run(['docker', 'pull', desired['image']])
        write(compose_path, json.dumps(compose, indent=2) + '\n')
        up('cpa', desired['image'])
    result['cpa_models'] = wait_for(cpa_models)
    if changed_models:
        rendered = yaml.safe_dump(config, sort_keys=False)
        assert yaml.safe_load(rendered) == config
        write(config_path, rendered)
        up('proxy', before['proxy']['Image'])
    wait_for(proxy_ready)
    assert inspect('proxy')['Image'] == before['proxy']['Image']
    if not changed_models:
        assert inspect('proxy')['Id'] == before['proxy']['Id']
        if backup:
            assert config_path.read_bytes() == (backup / config_path.name).read_bytes()
    if not catalog_changed:
        assert cpa_config_path.read_text() == cpa_original
    for service in ('postgres', 'redis', 'caddy'):
        assert inspect(service)['Id'] == before[service]['Id']
    version = run(['docker', 'exec', 'litellm-remote-cpa-1', './CLIProxyAPI', '--help']).decode().splitlines()[0]
    result.update(version=version, backup=str(backup) if backup else None)
    print(json.dumps(result))
except Exception as error:
    if backup:
        for path in (compose_path, config_path, cpa_config_path):
            if path == cpa_config_path:
                path.write_text((backup / path.name).read_text())
            else:
                write(path, (backup / path.name).read_text())
        if image_changed:
            up('cpa', before['cpa']['Image'])
        if changed_models:
            up('proxy', before['proxy']['Image'])
        wait_for(proxy_ready)
    # Never expose provider responses, configuration or subprocess stderr.
    print(json.dumps({'failed': True, 'error_type': type(error).__name__, 'rolled_back': bool(backup), 'backup': str(backup)}))
    sys.exit(1)
