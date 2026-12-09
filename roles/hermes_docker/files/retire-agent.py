#!/usr/bin/env python3
"""Stop an explicitly retired standalone stack, preserving state and peer services."""
import argparse
import copy
import fcntl
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import yaml


def run(args):
    return subprocess.check_output(args, stderr=subprocess.PIPE, text=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--agent', choices=['sabine'], required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    root, name = args.root, args.agent
    compose = root / 'docker-compose.yml'
    watchdog = Path('/usr/local/sbin/hermes-docker-watchdog')
    names = ['caddy-hermes-' + name, 'hermes-' + name, 'ts-hermes-' + name]
    current = json.loads(run(['docker', 'inspect', *names]))
    assert all(c['Config']['Labels']['com.docker.compose.project'] == 'hermes-agents' for c in current)
    target = next(c for c in current if c['Name'] == '/hermes-' + name)
    data = root / name / 'data'
    assert any(m['Source'] == str(data) and m['Destination'] == '/opt/data' for m in target['Mounts'])
    config = yaml.safe_load(compose.read_text()); desired = copy.deepcopy(config)
    for n in names:
        desired['services'][n]['restart'] = 'no'
        desired['services'][n]['profiles'] = ['retired']
    assert {k:v for k,v in desired['services'].items() if k not in names} == {k:v for k,v in config['services'].items() if k not in names}
    old_watchdog = watchdog.read_text()
    new_watchdog = old_watchdog.replace('  "sabine"\n', '')
    changed = desired != config or old_watchdog != new_watchdog or any(c['State']['Running'] or c['HostConfig']['RestartPolicy']['Name'] != 'no' for c in current)
    if not args.apply or not changed:
        print(json.dumps({'changed':changed,'applied':False,'target_containers':len(names)}));return
    lock = open('/run/lock/hermes-docker-watchdog.lock','a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if target['State']['Running']:
        check = '''import sys,asyncio,json,logging
from pathlib import Path
sys.path.insert(0,'/opt/hermes');logging.disable(logging.CRITICAL)
from hermes_cli.gateway_runtime import discover_gateway_endpoint
from hermes_cli.gateway_client import connect_gateway
async def main():
 d=discover_gateway_endpoint(Path('/opt/data'))
 async with connect_gateway(endpoint=d.endpoint) as c:
  r=await c.rpc('session.active_list')
  print(json.dumps({'active':len(r.get('sessions',[]))}))
asyncio.run(main())'''
        status = json.loads(run(['docker','exec','--user','10000','hermes-'+name,'/opt/hermes/.venv/bin/python','-B','-c',check]))
        assert status['active'] == 0, 'Active sessions: retirement deferred'
    jobs = data / 'cron/jobs.json'
    if jobs.exists():
        d = json.loads(jobs.read_text()); entries = d.get('jobs',[]) if isinstance(d,dict) else d
        assert not any(j.get('enabled',True) for j in entries), 'Enabled jobs require review'
    peers = json.loads(run(['docker','inspect',*[n for n in run(['docker','ps','--format','{{.Names}}']).splitlines() if n.startswith('hermes-') and n!='hermes-'+name]]))
    before = {c['Name']:(c['Id'],c['State']['StartedAt'],c['Config']['Env']) for c in peers}
    backup = Path(tempfile.mkdtemp(prefix='retired-sabine-',dir=root));backup.chmod(0o700)
    shutil.copy2(compose, backup/'docker-compose.yml');(backup/'docker-compose.yml').chmod(0o600)
    shutil.copy2(watchdog, backup/'watchdog');(backup/'watchdog').chmod(0o600)
    (backup/'policies.json').write_text(json.dumps({c['Name'].lstrip('/'):c['HostConfig']['RestartPolicy'] for c in current}));(backup/'policies.json').chmod(0o600)
    # Persist fail-closed startup policy before stopping; never run compose up here.
    compose.write_text(yaml.safe_dump(desired,sort_keys=False))
    try:
        run(['docker','compose','-f',str(compose),'config','--quiet'])
        watchdog.write_text(new_watchdog)
        run(['bash','-n',str(watchdog)])
    except Exception:
        shutil.copy2(backup/'docker-compose.yml',compose);shutil.copy2(backup/'watchdog',watchdog);raise
    run(['docker','update','--restart=no',*names])
    run(['docker','stop','--time','60',*names])
    archive=backup/'state.tar.gz'
    with tarfile.open(archive,'w:gz',dereference=False) as t:t.add(root/name,arcname=name)
    archive.chmod(0o600)
    with tarfile.open(archive) as t:
        for f in ['data/config.yaml','data/state.db']:
            member=t.extractfile(name+'/'+f)
            assert member and hashlib.sha256(member.read()).digest()==hashlib.sha256((root/name/f).read_bytes()).digest()
    after=json.loads(run(['docker','inspect',*names]))
    assert all(not c['State']['Running'] and c['HostConfig']['RestartPolicy']['Name']=='no' for c in after)
    peers_after=json.loads(run(['docker','inspect',*[c['Name'] for c in peers]]))
    assert before=={c['Name']:(c['Id'],c['State']['StartedAt'],c['Config']['Env']) for c in peers_after}
    print(json.dumps({'changed':True,'applied':True,'stopped':len(after),'restart_disabled':True,'archive_verified':True,'backup':backup.name,'peer_containers_and_access_env_unchanged':True}))


if __name__ == '__main__':
    try:main()
    except Exception as e:
        print(json.dumps({'error_class':type(e).__name__,'applied_state_requires_readback':True}))
        raise SystemExit(1)
