#!/usr/bin/env python3
"""Three read-only snapshots through Hermes Local's current remote MCP route."""
import json,pathlib,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parents[3]
helper=(ROOT/'scripts/benchmark_shopping_mcp.py').read_text().split('def normalized(')[0]
child=helper+'''
route=CONFIG
if RESOLVED_ONCE:
 import socket,urllib.parse
 host=urllib.parse.urlsplit(route['url']).hostname
 original=socket.getaddrinfo
 start=time.perf_counter();addresses=original(host,443,0,socket.SOCK_STREAM)
 print(json.dumps({'diagnostic':'resolve_once_in_probe_only','dns_seconds':time.perf_counter()-start}),flush=True)
 def resolved(name,port,*args,**kwargs):
  if name==host and int(port)==443:return addresses
  return original(name,port,*args,**kwargs)
 socket.getaddrinfo=resolved

m=MCP(route['url'],route['headers'].pop('x-litellm-api-key'))
m.headers.update(route['headers'])
if SHOPPING_ONLY:m.headers['x-mcp-servers']='shopping'
m.rpc('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'shopping-readonly-latency','version':'1'}})
names=[t['name'] for t in m.rpc('tools/list',{})['tools'] if 'shopping' in t['name'] or 'todoist' in t['name']]
tool='shopping-shopping_snapshot' if 'shopping-shopping_snapshot' in names else 'shopping_snapshot'
assert tool in names
print(json.dumps({'catalog':names,'url':route['url']}),flush=True)
for i in range(3):
 t=time.perf_counter();s,size=m.call(tool,{});elapsed=time.perf_counter()-t
 if isinstance(s,list):assert len(s)==1;s=s[0]
 assert s['complete'] is True and s['projectId']==PROJECT
 assert all(t['projectId']==PROJECT for t in s['tasks'])
 print(json.dumps({'sample':i+1,'seconds':elapsed,'request_id':s['request_id'],'complete':True,'bytes':size}),flush=True)
'''
parent='''import pathlib,yaml,json,re,subprocess
p=pathlib.Path('/opt/hermes-agents/local/data')
c=yaml.safe_load((p/'config.yaml').read_text())['mcp_servers']['litellm_remote']
env={}
for line in (p/'.env').read_text().splitlines():
 if '=' in line and not line.startswith('#'):
  k,v=line.split('=',1);env[k]=v.strip().strip('"').strip("'")
c={'url':c['url'],'headers':{k:re.sub(r'\\$\\{([^}]+)\\}',lambda m:env[m[1]],v) for k,v in c['headers'].items()}}
source='CONFIG='+repr(c)+'\\n'+CHILD
r=subprocess.run(['docker','exec','-i','hermes-local','python3','-'],input=source,text=True,capture_output=True)
if r.returncode:raise SystemExit('Snapshot probe failed; stderr withheld to protect credentials')
print(r.stdout,end='')
'''.replace('CHILD',repr(child.replace('SHOPPING_ONLY',repr('--shopping-only' in sys.argv)).replace('RESOLVED_ONCE',repr('--resolved-once' in sys.argv))))
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','sudo -n python3 -'],input=parent,text=True,capture_output=True)
if r.returncode:raise SystemExit(r.stderr)
print(r.stdout,end='')
