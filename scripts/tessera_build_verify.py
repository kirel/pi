#!/usr/bin/env python3
"""Explicit --start queues one compile-only job; the default only reads its status."""
import argparse
import shlex
import subprocess


PROBE = r'''
import asyncio,hashlib,json,sys
from pathlib import Path
import aiohttp
async def main():
    start=sys.argv[1]=='start'
    marker=Path('/data/remote-build-verification.json')
    base='http://127.0.0.1:8099'
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as client:
        async with client.get(base+'/api/inventory') as r:
            data=await r.json();assert r.status==200
        server=data['build_server']
        assert server['enabled'] and server['connection']=='online'
        assert server['server']['state']=='paired' and server['server']['host']=='100.84.166.99'
        if start and not marker.exists():
            profile=Path('/config/bildschirm-garage.yaml')
            assert profile.is_file()
            before=hashlib.sha256(profile.read_bytes()).hexdigest()
            async with client.post(base+'/api/firmware/jobs',
                    headers={'X-Screen-CSRF':data['csrf']},
                    json={'file':profile.name,'action':'build'}) as r:
                job=await r.json();assert r.status==200
            record={'id':job['id'],'profile':profile.name,'profile_sha256_before':before}
            marker.write_text(json.dumps(record));marker.chmod(0o600)
        assert marker.exists(),'No verification job; use --start explicitly'
        record=json.loads(marker.read_text())
        async with client.get(base+'/api/inventory') as r:
            data=await r.json()
        jobs=[j for j in data['line'] if j['id']==record['id']]
        assert len(jobs)==1,'Verification job no longer in recent build history'
        job=jobs[0]
        print(json.dumps({'job':{k:job.get(k) for k in
            ('id','file','action','state','stage','phase','where','server','remote','fallback','reason')},
            'profile_unchanged':hashlib.sha256(Path('/config',record['profile']).read_bytes()).hexdigest()==record['profile_sha256_before'],
            'remote_last':data['build_server'].get('last')}))
        if job['state']=='success':
            assert job['where']=='server' and not job.get('fallback')
            images=[]
            for p in Path('/data/build/bildschirm-garage/server').rglob('*.bin'):
                images.append({'path':str(p),'bytes':p.stat().st_size,
                               'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
            assert images,'No firmware artifact returned'
            print(json.dumps({'remote_artifacts':images}))
asyncio.run(main())
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', action='store_true')
    args = parser.parse_args()
    command = ('docker exec esp-screens python3 -c ' + shlex.quote(PROBE)
               + (' start' if args.start else ' status'))
    result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
                             'root@192.168.50.5', command], capture_output=True, text=True,
                            timeout=40)
    print(result.stdout, end='')
    if result.returncode:
        print('Verification failed; private exception details suppressed.')
    raise SystemExit(result.returncode)
