#!/usr/bin/env python3
"""Make better-mealie the only `mealie` server on the drift-preserved local proxy."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

import yaml

LEGACY_COMMAND = 'mealie-mcp-server'


def token(server):
    env = server.get('env', {})
    return env.get('MEALIE_API_TOKEN') or env.get('MEALIE_API_KEY')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    desired = json.load(sys.stdin)
    config_path, compose_path = args.root / 'config.yaml', args.root / 'compose.json'
    original_config, original_compose = config_path.read_bytes(), compose_path.read_bytes()
    config, compose = yaml.safe_load(original_config), json.loads(original_compose)
    server = desired['server']
    current = config['mcp_servers']
    # Keep the same household credential and origin; never substitute an account.
    for name in ('mealie', 'mealie_trial'):
        if name in current:
            assert token(current[name]) == server['env']['MEALIE_API_TOKEN'], 'credential differs: ' + name
            assert current[name]['env']['MEALIE_BASE_URL'] == server['env']['MEALIE_BASE_URL']
    assert server['access_groups'] == ['recipes']
    assert server['command'] == '/opt/better-mealie/src/.venv/bin/python'
    assert server['args'] == ['/opt/better-mealie/image-upload.py']

    before = json.loads(subprocess.check_output(['docker', 'inspect', 'litellm-proxy-container']))[0]
    assert before['Config']['Labels']['com.docker.compose.project.config_files'] == str(compose_path)
    cmd = ['docker', 'compose', '-p', 'litellm', '-f', str(compose_path)]
    live_hash = subprocess.check_output(cmd + ['config', '--hash', 'litellm-proxy'], text=True).split()[-1]
    assert live_hash == before['Config']['Labels']['com.docker.compose.config-hash'], 'Existing Compose drift: refuse recreation'
    subprocess.check_output(['docker', 'image', 'inspect', desired['image']])

    new_config, new_compose = copy.deepcopy(config), copy.deepcopy(compose)
    new_config['mcp_servers'].pop('mealie_trial', None)
    new_config['mcp_servers']['mealie'] = server
    service = new_compose['services']['litellm-proxy']
    service['image'] = desired['image']
    env_list = isinstance(service['environment'], list)
    env = dict(item.split('=', 1) for item in service['environment']) if env_list else service['environment']
    extra = [v for v in env.get('LITELLM_MCP_STDIO_EXTRA_COMMANDS', '').split(',')
             if v and v not in (LEGACY_COMMAND, server['command'])]
    if Path(server['command']).name not in extra:
        extra.append(Path(server['command']).name)
    env['LITELLM_MCP_STDIO_EXTRA_COMMANDS'] = ','.join(extra)
    if env_list:
        service['environment'] = [k + '=' + v for k, v in env.items()]

    # No model, other MCP server, service, volume, port, network or credential changes.
    untouched = ('mealie', 'mealie_trial')
    assert {k: v for k, v in new_config.items() if k != 'mcp_servers'} == {k: v for k, v in config.items() if k != 'mcp_servers'}
    assert ({k: v for k, v in new_config['mcp_servers'].items() if k not in untouched} ==
            {k: v for k, v in config['mcp_servers'].items() if k not in untouched})
    assert {k: v for k, v in new_compose['services'].items() if k != 'litellm-proxy'} == \
        {k: v for k, v in compose['services'].items() if k != 'litellm-proxy'}

    changed = new_config != config or new_compose != compose
    if not args.apply or not changed:
        print(json.dumps({'changed': changed, 'applied': False, 'compose_matches_live': True,
                          'same_household_credential': True, 'removed_trial': 'mealie_trial' in current}))
        return

    backup = Path(tempfile.mkdtemp(prefix='mealie-cutover-before-', dir=args.root))
    for path in (config_path, compose_path):
        shutil.copy2(path, backup / path.name)
        (backup / path.name).chmod(0o600)

    def recreate():
        subprocess.run(cmd + ['up', '-d', '--no-deps', '--no-build', '--pull', 'never', 'litellm-proxy'],
                       check=True, capture_output=True)

    def healthy():
        for _ in range(45):
            try:
                with urllib.request.urlopen('https://litellm.kirelabs.org/health/readiness', timeout=5) as response:
                    if response.status == 200:
                        return True
            except Exception:
                pass
            time.sleep(2)
        return False

    assert config_path.read_bytes() == original_config and compose_path.read_bytes() == original_compose, 'Concurrent config change'
    try:
        config_path.write_text(yaml.safe_dump(new_config, sort_keys=False))
        config_path.chmod(0o600)
        compose_path.write_text(json.dumps(new_compose))
        compose_path.chmod(0o600)
        recreate()
        assert healthy(), 'readiness failed'
        after = json.loads(subprocess.check_output(['docker', 'inspect', 'litellm-proxy-container']))[0]
        expected = json.loads(subprocess.check_output(['docker', 'image', 'inspect', desired['image']]))[0]['Id']
        assert after['Image'] == expected
        print(json.dumps({'changed': True, 'applied': True, 'healthy': True, 'image_verified': True,
                          'rollback_saved': backup.name}))
    except Exception:
        for path in (config_path, compose_path):
            shutil.copy2(backup / path.name, path)
        recreate()
        print(json.dumps({'applied': False, 'rolled_back': True, 'healthy': healthy()}))
        raise SystemExit(1)


try:
    main()
except SystemExit:
    raise
except Exception as error:
    import traceback
    print(json.dumps({'changed': False, 'error': type(error).__name__, 'message': str(error)[:120] if isinstance(error, AssertionError) else '',
                      'line': traceback.extract_tb(error.__traceback__)[-1].lineno}))
    raise SystemExit(1)
