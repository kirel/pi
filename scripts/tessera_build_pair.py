#!/usr/bin/env python3
"""Pair only the dedicated receiver; keep its one-time key out of output and arguments."""
import json
import shlex
import subprocess


IDENTITY = r'''
import hashlib,json,re,subprocess
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from pathlib import Path
key=Path('/config/.device-builder-peer-link-key.bin').read_bytes()
pin=hashlib.sha256(X25519PrivateKey.from_private_bytes(key).public_key().public_bytes_raw()).hexdigest()
print(json.dumps({'pin':pin}))
'''

PAIR = r'''
import asyncio,json,sys,aiohttp
async def main():
    expected=json.load(sys.stdin)
    base='http://127.0.0.1:8099'
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as client:
        async with client.get(base+'/api/inventory') as r:
            inventory=await r.json();assert r.status==200
        headers={'X-Screen-CSRF':inventory['csrf']}
        async with client.get(base+'/api/build-server') as r:
            current=await r.json()
        if current.get('server'):
            assert current['server']['host']==expected['host'], 'Existing server differs; refusing to replace it'
        async with client.post(base+'/api/build-server/preview',headers=headers,
                json={'host':expected['host'],'port':6055}) as r:
            preview=await r.json();assert r.status==200
        assert preview['pin']==expected['pin'], 'Receiver fingerprint mismatch'
        print(json.dumps({'verified_receiver_fingerprint':preview['pin']}))
        if not current.get('server') or current['server']['state']!='paired':
            async with client.post(base+'/api/build-server/pair',headers=headers,
                    json={'host':expected['host'],'port':6055,'key':expected['key']}) as r:
                current=await r.json();assert r.status==200 and current['server']['state']=='paired'
        if not current['enabled']:
            async with client.put(base+'/api/build-server',headers=headers,json={'enabled':True}) as r:
                assert r.status==200;await r.read()
        for _ in range(20):
            async with client.get(base+'/api/build-server') as r:
                state=await r.json()
            if state['connection']=='online':break
            await asyncio.sleep(1)
        assert state['connection']=='online' and state['enabled']
        print(json.dumps({k:state[k] for k in ('enabled','connection','server','queue','building','error')}))
asyncio.run(main())
'''


def ssh(host, command, **kwargs):
    result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
                             host, command], capture_output=True, timeout=90, **kwargs)
    if result.returncode:
        raise RuntimeError('Private remote operation failed; details suppressed')
    return result.stdout


if __name__ == '__main__':
    import re
    try:
        identity = json.loads(ssh('daniel@192.168.50.10',
            'sudo -n docker exec tessera-build python3 -c ' + shlex.quote(IDENTITY)))
        identity['host'] = ssh('daniel@192.168.50.10',
            'docker exec ts-tessera-build tailscale ip -4').decode().strip()
        logs = ssh('daniel@192.168.50.10', 'docker logs tessera-build 2>&1').decode()
        keys = re.findall(r'(?m)^\s+([A-HJKMNP-TV-Z2-9]{4}(?:-[A-HJKMNP-TV-Z2-9]{4}){3})\s*$', logs)
        identity['key'] = keys[-1] if keys else ''
        result = ssh('root@192.168.50.5',
            'docker exec -i esp-screens python3 -c ' + shlex.quote(PAIR),
            input=json.dumps(identity).encode())
        print(result.decode(), end='')
    except Exception:
        raise SystemExit('Pairing failed; secret-bearing diagnostics suppressed. No fingerprint override attempted.')
