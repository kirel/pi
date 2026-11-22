#!/usr/bin/env python3
"""Bounded DNS-only UDP/TCP matrix, no remote files or configuration changes."""
import json,pathlib,subprocess,sys
REMOTE=r'''
import socket,struct,time,json,os,concurrent.futures
scope=SCOPE
if scope=='container':
 pid=int(subprocess_output(['docker','inspect','hermes-local','--format','{{.State.Pid}}']))
 fd=os.open('/proc/'+str(pid)+'/ns/net',os.O_RDONLY);os.setns(fd,0);os.close(fd)
servers=['127.0.0.11' if scope=='container' else '127.0.0.53','192.168.50.4','100.100.100.100','1.1.1.1','192.168.50.5']
names=['litellm-remote.kirelabs.org','n8n.kirelabs.org']
def probe(args):
 server,name,typ,transport=args
 ident=int.from_bytes(os.urandom(2),'big')
 q=struct.pack('!6H',ident,256,1,0,0,0)+b''.join(bytes([len(p)])+p.encode() for p in name.split('.'))+b'\0'+struct.pack('!HH',typ,1)
 t=time.perf_counter();out=dict(scope=scope,server=server,name=name,qtype=typ,transport=transport)
 try:
  with socket.socket(socket.AF_INET,socket.SOCK_STREAM if transport=='tcp' else socket.SOCK_DGRAM) as s:
   s.settimeout(6 if server=='127.0.0.11' else 1.2)
   if transport=='udp':s.sendto(q,(server,53));r=s.recv(4096)
   else:
    s.connect((server,53));s.sendall(struct.pack('!H',len(q))+q)
    def read(n):
     b=b''
     while len(b)<n:
      v=s.recv(n-len(b))
      if not v:raise EOFError()
      b+=v
     return b
    r=read(struct.unpack('!H',read(2))[0])
   h=struct.unpack('!6H',r[:12]);assert h[0]==ident
   out.update(status='response',rcode=h[1]&15,answers=h[3],truncated=bool(h[1]&512))
 except Exception as e:out['status']=type(e).__name__
 out['seconds']=time.perf_counter()-t
 return out
jobs=[(s,n,t,p) for s in servers for n in names for t in (1,28) for p in ('udp','tcp')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for r in pool.map(probe,jobs):print(json.dumps(r),flush=True)
'''
REMOTE='import subprocess\ndef subprocess_output(a):return subprocess.check_output(a,text=True)\n'+REMOTE
rows=[]
for scope in ['host','container']:
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','sudo -n python3 -'],input=REMOTE.replace('SCOPE',repr(scope)),capture_output=True,text=True,check=True)
 rows += [json.loads(x) for x in p.stdout.splitlines()]
for r in rows:print(json.dumps(r))
assert len(rows)==80
