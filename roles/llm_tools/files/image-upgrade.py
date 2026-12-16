#!/usr/bin/env python3
"""Image-only Compose transaction with a host-local acknowledgement watchdog.

No credentials leave the host. A fresh PostgreSQL archive and the original
Compose/config are retained privately. The operator must explicitly accept after
native client checks; otherwise the old image is restored automatically.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

os.umask(0o077)
SITE, ACTION = sys.argv[1:3]
assert SITE in ('local', 'remote')
ROOT = Path('/home/daniel/config/litellm' if SITE == 'local' else '/opt/litellm-remote')
STATE = Path('/var/lib/litellm-image-upgrade')
IMAGE = f'local/litellm-{SITE}:1.113.5-preserved-mcp'
SERVICE = 'litellm-proxy' if SITE == 'local' else 'proxy'
CONTAINER = 'litellm-proxy-container' if SITE == 'local' else 'litellm-remote-proxy-1'
DB = 'litellm-postgres' if SITE == 'local' else 'litellm-remote-postgres-1'
ORIGIN = 'https://litellm' + ('-remote' if SITE == 'remote' else '') + '.kirelabs.org'
STATE.mkdir(mode=0o700, exist_ok=True)


def run(args, **kw):
    return subprocess.run(args, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, **kw).stdout


def write(path, data):
    tmp = path.with_suffix(path.suffix + '.new')
    tmp.write_text(json.dumps(data, indent=2) + '\n')
    tmp.chmod(0o600)
    os.replace(tmp, path)


def inspect(name):
    return json.loads(run(['docker', 'inspect', name]))[0]


def version():
    return run(['docker', 'exec', CONTAINER, 'python', '-c',
                'import importlib.metadata; print(importlib.metadata.version("litellm"))']).decode().strip()


def healthy():
    with urllib.request.urlopen(ORIGIN + '/health/readiness', timeout=10) as r:
        assert r.status == 200
    with urllib.request.urlopen(ORIGIN + '/ui/', timeout=10) as r:
        assert r.status == 200


def wait_health(expected):
    for _ in range(60):
        try:
            healthy()
            assert version() == expected
            return
        except Exception:
            time.sleep(5)
    raise RuntimeError('health_or_version_failed')


def compose_args():
    args = ['docker', 'compose', '-p', 'litellm' if SITE == 'local' else 'litellm-remote',
            '-f', str(ROOT / 'compose.json')]
    if SITE == 'remote':
        args += ['-f', str(ROOT / 'dns.override.yml')]
    return args


def up(image):
    override = STATE / 'image.override.json'
    state = json.loads((STATE / 'transaction.json').read_text())
    overrides = state.get('candidate_environment_overrides', state.get('environment_overrides', {})) if image == IMAGE else state.get('environment_overrides', {})
    write(override, {'services': {SERVICE: {'image': image,
        'entrypoint': inspect(image)['Config']['Entrypoint'],
        'environment': overrides}}})
    run(compose_args() + ['-f', str(override), 'up', '-d', '--no-deps',
                         '--no-build', '--pull', 'never', SERVICE], timeout=240)


def neighbours():
    rows = json.loads(run(['docker', 'inspect'] + run(['docker', 'ps', '-q']).decode().split()))
    return {d['Name']: [d['Id'], d['State']['StartedAt']] for d in rows if d['Name'] != '/' + CONTAINER}


def check_stdio_scope(approval):
    import yaml
    config = yaml.safe_load((ROOT / 'config.yaml').read_text())
    aliases = {k for k, v in config.get('mcp_servers', {}).items()
               if v.get('transport') == 'stdio' or v.get('command')}
    assert aliases == set(approval['aliases']) == {'fetch', 'tavily', 'n8n', 'notion'}, 'unexpected_stdio_catalog'
    query = "SELECT count(*) FROM \"LiteLLM_MCPServerTable\" WHERE lower(transport)='stdio' OR command IS NOT NULL;"
    assert run(['docker', 'exec', DB, 'psql', '-U', 'litellm', '-d', 'litellm', '-tAc', query]).strip() == b'0', 'unexpected_db_stdio'


def rollback(state):
    if state.get('accepted') or state.get('rolled_back'):
        subprocess.run(['systemctl', 'stop', 'litellm-image-upgrade-rollback.timer'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    backup = Path(state['backup'])
    shutil.copy2(backup / 'compose.json', ROOT / 'compose.json')
    up(state['old_image'])
    wait_health(state['old_version'])
    state['rolled_back'] = True
    write(STATE / 'transaction.json', state)
    subprocess.run(['systemctl', 'stop', 'litellm-image-upgrade-rollback.timer'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    if ACTION == 'stage':
        build_hash = hashlib.sha256((STATE / 'Dockerfile').read_bytes()).hexdigest()
        exists = subprocess.run(['docker', 'image', 'inspect', IMAGE], stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL).returncode == 0
        exists = exists and inspect(IMAGE)['Config'].get('Labels', {}).get('io.kirelabs.litellm-build') == build_hash
        if not exists:
            run(['docker', 'build', '--pull=false', '--label', 'io.kirelabs.litellm-build=' + build_hash,
                 '-t', IMAGE, str(STATE)], timeout=1800)
        output = run(['docker', 'run', '--rm', '--network', 'none', '-e',
                      'LITELLM_LOCAL_MODEL_COST_MAP=True', '--entrypoint', 'python', IMAGE,
                      '-c', 'import importlib.metadata; print(importlib.metadata.version("litellm"))'])
        assert output.decode().strip() == '1.113.5'
        run(['docker', 'run', '--rm', '--network', 'none', '-e',
             'LITELLM_LOCAL_MODEL_COST_MAP=True', IMAGE, '--help'], timeout=90)
        print(json.dumps({'changed': not exists, 'image': IMAGE, 'version': '1.113.5',
                          'needs_upgrade': inspect(CONTAINER)['Image'] != inspect(IMAGE)['Id']}))
        return

    lock = (STATE / 'lock').open('w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    state_path = STATE / 'transaction.json'
    if ACTION in ('rollback', 'accept'):
        state = json.loads(state_path.read_text())
        if ACTION == 'rollback':
            rollback(state)
        else:
            assert not state.get('rolled_back')
            if state.get('stdio_approval'):
                check_stdio_scope(state['stdio_approval'])
            healthy()
            assert version() == '1.113.5'
            assert neighbours() == state['neighbours'], 'neighbour_changed'
            assert hashlib.sha256((ROOT / 'config.yaml').read_bytes()).hexdigest() == state['config_hash']
            compose = json.loads((ROOT / 'compose.json').read_text())
            compose['services'][SERVICE]['image'] = IMAGE
            compose['services'][SERVICE]['entrypoint'] = inspect(IMAGE)['Config']['Entrypoint']
            original_env = compose['services'][SERVICE].get('environment', {})
            if isinstance(original_env, list):
                compose['services'][SERVICE]['environment'] = dict(
                    entry.split('=', 1) if '=' in entry else (entry, None) for entry in original_env)
            for key, value in state.get('candidate_environment_overrides', state.get('environment_overrides', {})).items():
                if value is None:
                    compose['services'][SERVICE].get('environment', {}).pop(key, None)
                else:
                    compose['services'][SERVICE].setdefault('environment', {})[key] = value
            write(ROOT / 'compose.json', compose)
            state['accepted'] = True
            write(state_path, state)
            subprocess.run(['systemctl', 'stop', 'litellm-image-upgrade-rollback.timer'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(json.dumps({'accepted': bool(state.get('accepted')), 'rolled_back': bool(state.get('rolled_back'))}))
        return

    assert ACTION == 'apply'
    if inspect(CONTAINER)['Image'] == inspect(IMAGE)['Id']:
        healthy()
        print(json.dumps({'changed': False, 'version': version()}))
        return
    healthy()
    old = inspect(CONTAINER)
    rendered = json.loads(run(compose_args() + ['config', '--format', 'json']))['services'][SERVICE]
    env = dict(x.split('=', 1) for x in old['Config']['Env'] if '=' in x)
    approval_file = STATE / 'stdio-approval.json'
    approval = json.loads(approval_file.read_text()) if SITE == 'remote' and approval_file.exists() else {}
    approved_stdio = approval.get('enabled') is True
    if approved_stdio:
        check_stdio_scope(approval)
    assert approved_stdio or env.get('LITELLM_ENABLE_MCP_STDIO', '').strip().lower() == 'true', 'stdio_opt_in_required'
    environment_overrides = {k: env.get(k) for k, v in rendered.get('environment', {}).items()
                             if str(v) != env.get(k)}
    # Only known non-secret runtime drift can be preserved automatically.
    assert set(environment_overrides) <= {'LITELLM_MCP_STDIO_EXTRA_COMMANDS', 'PATH',
        'UV_COMPILE_BYTECODE', 'UV_LINK_MODE', 'UV_TOOL_BIN_DIR'}, 'unreviewed_compose_env_drift'
    candidate_environment_overrides = dict(environment_overrides)
    if approved_stdio:
        candidate_environment_overrides['LITELLM_ENABLE_MCP_STDIO'] = 'true'
    # Refuse stale Compose snapshots that would change mounts or command.
    actual_mounts = {(m['Source'], m['Destination'], m['RW']) for m in old['Mounts']}
    planned_mounts = {(m['source'], m['target'], not m.get('read_only', False)) for m in rendered.get('volumes', [])}
    assert actual_mounts == planned_mounts, 'compose_mount_drift'
    assert rendered.get('command') == old['Config']['Cmd'], 'compose_command_drift'
    # 1.113.5 replaces these old accounting queue models. Never discard backlog.
    if SITE == 'local':
        for table in ('LiteLLM_AccountingEvent', 'LiteLLM_AccountingDelivery'):
            query = 'SELECT count(*) FROM "' + table + '";'
            count = run(['docker', 'exec', DB, 'psql', '-U', 'litellm', '-d', 'litellm', '-tAc', query])
            assert count.strip() == b'0', 'legacy_accounting_backlog'
    backup = Path(tempfile.mkdtemp(prefix='backup-', dir=STATE))
    for filename in ('config.yaml', 'compose.json', 'dns.override.yml'):
        if (ROOT / filename).exists():
            shutil.copy2(ROOT / filename, backup / filename)
            (backup / filename).chmod(0o600)
    write(backup / 'runtime.json', old)
    with (backup / 'database.dump').open('wb') as output:
        subprocess.run(['docker', 'exec', DB, 'pg_dump', '-U', 'litellm', '-d', 'litellm', '-Fc', '-Z', '1'],
                       stdout=output, stderr=subprocess.PIPE, check=True, timeout=1800)
    with (backup / 'database.dump').open('rb', buffering=0) as source:
        assert source.read(5) == b'PGDMP'
        source.seek(0)
        run(['docker', 'exec', '-i', DB, 'pg_restore', '--list'], stdin=source, timeout=60)
    if approved_stdio:
        check_stdio_scope(approval)
    state = {'backup': str(backup), 'old_image': old['Image'], 'old_version': version(),
             'neighbours': neighbours(), 'environment_overrides': environment_overrides,
             'candidate_environment_overrides': candidate_environment_overrides,
             'stdio_approval': approval if approved_stdio else None,
             'config_hash': hashlib.sha256((ROOT / 'config.yaml').read_bytes()).hexdigest()}
    write(state_path, state)
    subprocess.run(['systemctl', 'stop', 'litellm-image-upgrade-rollback.timer'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(['systemctl', 'reset-failed', 'litellm-image-upgrade-rollback.service'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run(['systemd-run', '--unit=litellm-image-upgrade-rollback', '--on-active=15m',
         '--timer-property=AccuracySec=1s', '/usr/bin/python3', __file__, SITE, 'rollback'])
    try:
        up(IMAGE)
        wait_health('1.113.5')
        current_env = dict(x.split('=', 1) for x in inspect(CONTAINER)['Config']['Env'] if '=' in x)
        allowed_changed = {'LITELLM_RELEASE_TAG'} | ({'LITELLM_ENABLE_MCP_STDIO'} if approved_stdio else set())
        assert all(current_env.get(k) == v for k, v in env.items() if k not in allowed_changed), 'runtime_environment_changed'
        assert current_env.get('LITELLM_ENABLE_MCP_STDIO', '').lower() == 'true', 'stdio_opt_in_required'
        assert all(current_env.get(k) is None for k, v in environment_overrides.items() if v is None)
        assert neighbours() == state['neighbours'], 'neighbour_changed'
        print(json.dumps({'changed': True, 'version': version(), 'awaiting_acceptance': True,
                          'database_archive_verified': True}))
    except Exception:
        rollback(state)
        raise


try:
    main()
except Exception as error:
    # Never relay Compose, provider, configuration or database output.
    reason = str(error) if str(error) in {'stdio_opt_in_required', 'compose_mount_drift',
        'compose_command_drift', 'unreviewed_compose_env_drift', 'legacy_accounting_backlog',
        'runtime_environment_changed', 'neighbour_changed', 'unexpected_stdio_catalog', 'unexpected_db_stdio'} else None
    print(json.dumps({'failed': True, 'error_type': type(error).__name__, 'reason': reason}))
    sys.exit(1)
