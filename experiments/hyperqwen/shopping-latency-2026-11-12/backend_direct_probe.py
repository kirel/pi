#!/usr/bin/env python3
"""Read-only n8n snapshots; token consumed solely on Dashserv, no payload output."""
import pathlib,subprocess
root=pathlib.Path(__file__).resolve().parents[3]
helper=(root/'scripts/benchmark_shopping_mcp.py').read_text().split('def normalized(')[0]
remote=helper+'''
import yaml
s=yaml.safe_load(open('/opt/litellm-remote/config.yaml'))['mcp_servers']['shopping']
for route,url in [('public',s['url']),('tailnet_backend','http://100.121.44.75:5678/mcp/shopping-experiment')]:
 m=MCP(url,s['auth_value']);m.rpc('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'shopping-readonly-stages','version':'1'}})
 for i in range(3):
  start=time.perf_counter();snap,size=m.call('shopping_snapshot',{});elapsed=time.perf_counter()-start
  if isinstance(snap,list):assert len(snap)==1;snap=snap[0]
  assert snap['complete'] and snap['projectId']==PROJECT
  print(json.dumps({'route':route,'sample':i+1,'seconds':elapsed,'request_id':snap['request_id'],'complete':True}),flush=True)
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@77.90.42.61','sudo -n python3 -'],input=remote,text=True,capture_output=True)
if r.returncode:raise SystemExit('Read-only backend probe failed; stderr withheld')
print(r.stdout,end='')
