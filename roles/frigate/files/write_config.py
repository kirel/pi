"""Resolve only selected camera fields on AI Lab; deliver directly to NUC."""
import base64
import json
import subprocess
import sys
from urllib.parse import quote

spec = json.load(sys.stdin)
def read(ref):
    return subprocess.check_output(['/usr/local/bin/op-sa', 'read', ref], stderr=subprocess.DEVNULL).decode().rstrip('\n')
config = base64.b64decode(spec['template']).decode()
config = config.replace('CAMERA_PASSWORD_PLACEHOLDER', quote(read(spec['password_ref']), safe=''))
# Secret remains in stdin, never an argument, log, or controller result.
writer = '''import os,sys,pathlib
p=pathlib.Path(sys.argv[1]); b=sys.stdin.buffer.read()
if p.exists() and p.read_bytes()==b: print("unchanged")
else:
 t=p.with_suffix(".tmp"); fd=os.open(t,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
 with os.fdopen(fd,"wb") as f: f.write(b)
 os.replace(t,p); print("changed")
'''
import shlex
cmd = 'python3 -c ' + shlex.quote(writer) + ' ' + shlex.quote(spec['destination'])
r = subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=5',spec['target'],cmd], input=config.encode(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20)
if r.returncode: raise SystemExit('Config delivery failed')
print(r.stdout.decode().strip())
