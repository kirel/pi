#!/usr/bin/env python3
"""Host-side final guard immediately before an already-authorized reboot."""
import json,subprocess,urllib.request

def get(url):
    with urllib.request.urlopen(url,timeout=10) as r:return json.load(r)
status=get('http://127.0.0.1:9292/upstream/Qwen3.8-Flash-Next-IQ3_XXS-Strata/v1/status')
assert status['activity']['in_flight']==0,'Strata request active; reboot cancelled'
q=json.loads(subprocess.check_output(['docker','exec','comfyui','curl','-fsS','http://127.0.0.1:8188/queue']))
assert not q['queue_running'] and not q['queue_pending'],'ComfyUI queue active; reboot cancelled'
code="""import asyncio,json
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
async def main():
 async with streamablehttp_client('http://127.0.0.1:7860/mcp') as (r,w,_):
  async with ClientSession(r,w) as s:
   await s.initialize()
   result=await s.call_tool('wangp_session',{'action':'list_queue','arguments':{}})
   assert not result.isError
   d=result.structuredContent
   assert d['total_count']==0,d
asyncio.run(main())
"""
subprocess.run(['docker','exec','-i','wan2gp','/opt/venv/bin/python','-'],input=code,text=True,check=True,timeout=30)
util=subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu','--format=csv,noheader,nounits'],text=True)
assert all(int(x.strip())==0 for x in util.splitlines()),'GPU work active; reboot cancelled'
subprocess.run(['systemctl','reboot'],check=True)
