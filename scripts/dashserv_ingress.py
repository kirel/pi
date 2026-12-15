"""Reconcile a single Docker publication without restarting any application."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

os.umask(0o077)
cfg = json.load(sys.stdin)
root = Path('/opt/litellm-remote')
os.chdir(root)
caddy = 'litellm-remote-caddy-1'
firewall = Path('/usr/local/sbin/cloud-security-docker-user-firewall')
files = [root / 'Caddyfile', root / 'compose.json', firewall]
private = cfg['private'] + ':443:443'
public = cfg['address'] + ':443:8443'
rule = ['-p', 'tcp', '-m', 'conntrack', '--ctdir', 'ORIGINAL', '--ctorigdst',
        cfg['address'], '--ctorigdstport', '443', '--dport', '8443', '-j', 'RETURN']
chain = 'CLOUD-DOCKER-IN'
phase = cfg['phase']


def run(*cmd, data=None):
    return subprocess.run(cmd, input=data, capture_output=True, check=True, timeout=90).stdout


def execute(*args, data=None):
    return run('docker', 'exec', '-i', caddy, *args, data=data)


def config(action, data):
    return execute('caddy', action, '--config', '-', '--adapter', 'caddyfile', data=data)


def servers(data):
    return json.loads(config('adapt', data))['apps']['http']['servers']


def live():
    return json.loads(execute('curl', '-fsS', '--max-time', '5',
                              'http://localhost:2019/config/apps/http/servers/'))


def listeners(data):
    return {tuple(s['listen']): s for s in data.values()}


def install(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        os.fchmod(f.fileno(), path.stat().st_mode & 0o777)
    os.replace(f.name, path)


def allowed():
    return subprocess.run(['iptables', '-w', '-C', chain, *rule], capture_output=True).returncode == 0


def restore(backup):
    was_public = public in json.loads(files[1].read_bytes())["services"]["caddy"]["ports"]
    if allowed():
        run('iptables', '-w', '-D', chain, *rule)
    for path in files:
        install(path, (backup / path.name).read_bytes())
    if was_public:
        recreate()
    else:
        config('reload', files[0].read_bytes())
    assert not allowed() and not published() and live() == servers(files[0].read_bytes())
    print('changed: rollback verified')


def published():
    return public.split(':')[0] + ':443' in run('docker', 'port', caddy).decode().split()


def recreate():
    run(*compose, 'up', '-d', '--no-deps', '--force-recreate', '--pull', 'never',
        '--no-build', 'caddy', data=override)
    for _ in range(30):
        try:
            if live():
                return
        except subprocess.CalledProcessError:
            pass
        time.sleep(0.5)
    raise RuntimeError('Caddy did not become ready')


container = json.loads(run('docker', 'inspect', caddy))[0]
override = json.dumps({'services': {'caddy': {'image': container['Image']}}}).encode()
compose = ['docker', 'compose', '-f', 'compose.json', '-f', 'dns.override.yml', '-f', '-']
if phase in ('rollback', 'publish') or (phase == 'stage' and cfg['backup']):
    backup = Path(cfg['backup']).resolve()
    assert backup.parent == Path('/var/backups') and backup.name.startswith('dashserv-ingress-')
    assert all((backup / p.name).is_file() for p in files)
    assert (backup / 'image').read_text() == container['Image']
    if phase == 'rollback':
        restore(backup)
        sys.exit()

print('validating Caddy', flush=True)
candidate = cfg['caddy'].encode()
config('validate', candidate)
before = live()
after = servers(candidate)
assert before == servers(files[0].read_bytes())
assert listeners(before)[(':443',)] == listeners(after)[(':443',)]
assert set(listeners(after)) == {(':443',), (':8443',)}
edge = listeners(after)[(':8443',)]
assert edge['strict_sni_host'] and edge['protocols'] == ['h1', 'h2']
assert sorted(h for r in edge['routes'] for m in r.get('match', [])
              for h in m.get('host', [])) == sorted(cfg['domains'])
assert edge["routes"][-1]["handle"][0]["routes"][0]["handle"][0].get('abort') is True
print('private routes identical, public hosts and fallback verified', flush=True)
fw = cfg['firewall'].encode()
run('bash', '-n', data=fw)
old = firewall.read_bytes()
lines = [line for line in fw.splitlines(keepends=True) if b'--ctorigdst ' in line]
assert len(lines) == 1 and lines[0].decode().strip().endswith(' '.join(rule))
assert old in (fw, fw.replace(lines[0], b''))
assert run('iptables', '-S', 'DOCKER-USER').decode().splitlines()[1] == '-A DOCKER-USER -j ' + chain
rules = run('iptables', '-S', chain).decode().splitlines()[1:]
idx = rules.index('-A CLOUD-DOCKER-IN -o docker0 -j DROP') + 1
assert '-A CLOUD-DOCKER-IN -o br+ -j DROP' in rules
print('firewall delta verified', flush=True)
assert run(*compose, 'config', '--hash', 'caddy', data=override).decode().strip().endswith(
    container['Config']['Labels']['com.docker.compose.config-hash'])
doc = json.loads(files[1].read_bytes())
ports = doc['services']['caddy']['ports']
assert ports in ([private], [private, public])
assert published() == (public in ports) == allowed()
print('image, compose and bindings verified', flush=True)
if published():
    assert after == before and old == fw
    print('converged')
    sys.exit()
if phase == 'plan':
    print('planned: dedicated HTTPS port and one Docker guard rule')
elif phase == 'stage':
    if cfg['backup']:
        assert listeners(servers((backup / 'Caddyfile').read_bytes()))[(':443',)] == listeners(before)[(':443',)]
    else:
        assert set(listeners(before)) == {(':443',)}
        backup = Path(tempfile.mkdtemp(dir='/var/backups', prefix='dashserv-ingress-'))
        for path in files:
            shutil.copyfile(path, backup / path.name)
        (backup / 'image').write_text(container['Image'])
    print('backup', backup, flush=True)
    try:
        install(files[0], candidate)
        config('reload', candidate)
        assert live() == after and not published()
        print('changed: staged privately')
    except Exception:
        restore(backup)
        raise
elif phase == 'publish':
    assert before == after and (backup / 'compose.json').read_bytes() == files[1].read_bytes()
    assert (backup / firewall.name).read_bytes() == old
    ports.append(public)
    try:
        install(files[1], (json.dumps(doc, indent=2) + '\n').encode())
        run(*compose, 'config', '--quiet', data=override)
        recreate()
        assert live() == after and published()
        install(firewall, fw)
        run('iptables', '-w', '-I', chain, str(idx), *rule)
        assert allowed()
        print('changed: public HTTPS enabled')
    except Exception:
        restore(backup)
        raise
