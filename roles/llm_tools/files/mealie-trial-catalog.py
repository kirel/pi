#!/usr/bin/env python3
"""Add only the trial server to an existing, drift-preserved local proxy."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess
import time
import urllib.request
import yaml

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--apply', action='store_true')
    a = p.parse_args()
    desired = json.load(__import__('sys').stdin)
    root = a.root
    config_path, compose_path = root / 'config.yaml', root / 'compose.json'
    original_config = config_path.read_bytes()
    original_compose = compose_path.read_bytes()
    config = yaml.safe_load(original_config)
    compose = json.loads(original_compose)
    server = desired['server']
    # Use only the same household credential, never substitute a new account.
    assert server['env']['MEALIE_API_TOKEN'] == config['mcp_servers']['mealie']['env']['MEALIE_API_KEY']
    assert server['env']['MEALIE_BASE_URL'] == config['mcp_servers']['mealie']['env']['MEALIE_BASE_URL']
    assert server['access_groups'] == ['recipes_hausfee_trial']
    assert server['command'] == '/opt/better-mealie/src/.venv/bin/better-mealie-mcp'
    assert 'update_recipes_by_slug_image' not in server['allowed_tools']
    before = json.loads(subprocess.check_output(['docker','inspect','litellm-proxy-container']))[0]
    service = compose['services']['litellm-proxy']
    assert before['Config']['Labels']['com.docker.compose.project.config_files'] == str(compose_path)
    cmd = ['docker','compose','-p','litellm','-f',str(compose_path)]
    hash_output = subprocess.check_output(cmd+['config','--hash','litellm-proxy'], text=True).split()[-1]
    assert hash_output == before['Config']['Labels']['com.docker.compose.config-hash'], 'Existing Compose drift: refuse recreation'
    new_compose, new_config = copy.deepcopy(compose), copy.deepcopy(config)
    new_config['mcp_servers']['mealie_trial'] = server
    new_service = new_compose['services']['litellm-proxy']
    new_service['image'] = desired['image']
    env_list = isinstance(new_service['environment'], list)
    env = dict(item.split('=', 1) for item in new_service['environment']) if env_list else new_service['environment']
    extra = env.get('LITELLM_MCP_STDIO_EXTRA_COMMANDS','').split(',')
    extra = [v for v in extra if v != server['command']]
    if Path(server['command']).name not in extra:
        extra.append(Path(server['command']).name)
    env['LITELLM_MCP_STDIO_EXTRA_COMMANDS'] = ','.join(v for v in extra if v)
    if env_list:
        new_service['environment'] = [k + '=' + v for k,v in env.items()]
    # No model, other service, volume, port, networking or credential changes.
    assert {k:v for k,v in new_config.items() if k != 'mcp_servers'} == {k:v for k,v in config.items() if k != 'mcp_servers'}
    assert {k:v for k,v in new_config['mcp_servers'].items() if k != 'mealie_trial'} == {k:v for k,v in config['mcp_servers'].items() if k != 'mealie_trial'}
    changed = new_config != config or new_compose != compose
    if not a.apply or not changed:
        print(json.dumps({'changed':changed,'applied':False,'compose_matches_live':True,'same_household_credential':True}))
        raise SystemExit(0)
    import tempfile
    backup = Path(tempfile.mkdtemp(prefix='mealie-trial-before-', dir=root))
    for path in (config_path,compose_path):
        shutil.copy2(path,backup/path.name)
        (backup/path.name).chmod(0o600)
    def recreate():
        subprocess.run(cmd+['up','-d','--no-deps','--no-build','--pull','never','litellm-proxy'],check=True,capture_output=True)
    def healthy():
        for _ in range(24):
            try:
                with urllib.request.urlopen('https://litellm.kirelabs.org/health/readiness',timeout=5) as r:
                    if r.status == 200:
                        return True
            except Exception:
                pass
            time.sleep(2)
        return False
    assert config_path.read_bytes() == original_config and compose_path.read_bytes() == original_compose, 'Concurrent config change'
    try:
        config_path.write_text(yaml.safe_dump(new_config,sort_keys=False));config_path.chmod(0o600)
        compose_path.write_text(json.dumps(new_compose));compose_path.chmod(0o600)
        recreate()
        assert healthy(), 'readiness failed'
        after = json.loads(subprocess.check_output(['docker','inspect','litellm-proxy-container']))[0]
        expected = json.loads(subprocess.check_output(['docker','image','inspect',desired['image']]))[0]['Id']
        assert after['Image'] == expected
        print(json.dumps({'changed':True,'applied':True,'healthy':True,'image_verified':True,'rollback_saved':True}))
    except Exception:
        for path in (config_path,compose_path):
            shutil.copy2(backup/path.name,path)
        recreate()
        print(json.dumps({'applied':False,'rolled_back':True,'healthy':healthy()}))
        raise SystemExit(1)

try:
    main()
except Exception as error:
    import traceback
    print(json.dumps({'changed':False,'error':type(error).__name__, 'line':traceback.extract_tb(error.__traceback__)[-1].lineno}))
    raise SystemExit(1)
