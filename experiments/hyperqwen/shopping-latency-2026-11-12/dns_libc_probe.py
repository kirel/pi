#!/usr/bin/env python3
"""Two samples per hostname/family, in actual host and Hermes libc processes."""
import json,subprocess
source=r'''
import socket,time,json,concurrent.futures
names=['litellm-remote.kirelabs.org','n8n.kirelabs.org']
def probe(job):
 name,family,sample=job;t=time.perf_counter()
 try:
  a=socket.getaddrinfo(name,443,family,socket.SOCK_STREAM);status='success';answers=len(a)
 except socket.gaierror as e:status='gaierror:'+str(e.errno);answers=0
 return dict(name=name,family=family,sample=sample,seconds=time.perf_counter()-t,status=status,answers=answers)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for r in pool.map(probe,[(n,f,i) for n in names for f in (0,2,10) for i in (1,2)]):print(json.dumps(r))
'''
for scope,cmd in [('host','python3 -'),('container','docker exec -i hermes-local python3 -')]:
 p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10',cmd],input=source,capture_output=True,text=True,check=True)
 for line in p.stdout.splitlines():print(json.dumps(dict(scope=scope,**json.loads(line))))
