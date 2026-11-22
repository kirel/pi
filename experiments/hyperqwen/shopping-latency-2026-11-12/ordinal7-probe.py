#!/usr/bin/env python3
"""Read-only ordinal-7 evidence. No inference, shopping calls or config writes.
Only emits whitelisted config, hashes and instruction excerpts; never credentials.
"""
import json, pathlib, subprocess, datetime
OUT = pathlib.Path(__file__).resolve().parent
SSH = ['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no']
def run(host, command, source):
    p = subprocess.run(SSH+[host,command],input=source,text=True,capture_output=True,check=True)
    return json.loads(p.stdout)
HA = r'''
import json,pathlib,hashlib,re
b=pathlib.Path('/home/nuc/config/home-assistant')
e=next(e for e in json.loads((b/'.storage/core.config_entries').read_text())['data']['entries'] if e['entry_id']=='01KVRPTJ1FPEA837PXKHHD5251')
s=next(s for s in e['subentries'] if s['subentry_id']=='01KVRPW602YV1WE2J7WSFJYNP5');d=s['data'];p=d['prompt']
x={'entry_id':e['entry_id'],'subentry_id':s['subentry_id'],'modified_at':e['modified_at'],'domain':e['domain'],'endpoint':e['data']['base_url'],'auth':'existing API key, value omitted','server_options':{'pass_session_id':e['data'].get('server_options',{}).get('pass_session_id')},'prompt_chars':len(p),'prompt_sha256':hashlib.sha256(p.encode()).hexdigest(),'template_markers':re.findall(r'{{.*?}}|{%.*?%}',p),'integration_version':json.loads((b/'custom_components/local_openai/manifest.json').read_text())['version'],'options':{k:d.get(k) for k in ['model','temperature','parallel_tool_calls','always_continue_conversation','content_injection_method','chat_template_opts','request_body_opts']},'llm_hass_api_present':'llm_hass_api' in d,'instruction_excerpts':[]}
for n,l in enumerate(p.splitlines(),1):
 if any(t in l for t in ['skill_view','tool_search','tool_describe','Vorab geladener Skill','patches skill','this reference or']):x['instruction_excerpts'].append({'line':n,'text':l})
# Preserve proof of copied skill without storing the HA prompt / personal guidance.
start=p.index('# Einkaufsliste (Todoist)');end=p.index('\nGarage:',start) if '\nGarage:' in p[start:] else len(p)
x['copied_skill_chars']=len(p[start:end].strip());x['copied_skill_sha256']=hashlib.sha256(p[start:end].strip().encode()).hexdigest()
print(json.dumps(x,ensure_ascii=False))
'''
AI = r'''
import json,pathlib,hashlib,sqlite3,subprocess,yaml,urllib.request,ast
b=pathlib.Path('/opt/hermes-agents/local/data');cfg=yaml.safe_load((b/'config.yaml').read_text())
x={'skills_auto_load':cfg.get('skills',{}).get('auto_load'),'model':{k:v for k,v in cfg['model'].items() if k in ['default','provider','context_length']},'gateway_entries':[],'rules':{},'sessions':[]}
p=yaml.safe_load(pathlib.Path('/home/daniel/config/litellm/config.yaml').read_text())
for e in p['model_list']:
 if 'Qwen3.8-27B-Instruct-AutoRound-vLLM' in e['model_name']:
  q=e['litellm_params'];x['gateway_entries'].append({'name':e['model_name'],'params':{k:q[k] for k in ['model','temperature','top_p','top_k','min_p','presence_penalty','frequency_penalty','repetition_penalty','seed','max_tokens','extra_body'] if k in q}})
for name,f in [('USER.md',b/'memories/USER.md'),('MEMORY.md',b/'memories/MEMORY.md'),('main',pathlib.Path('/home/daniel/projects/agent-skills/skills/family/einkaufsliste/SKILL.md')),('patches',b/'skills/einkaufsliste-patches/SKILL.md')]:
 s=f.read_text();x['rules'][name]={'path':str(f),'sha256':hashlib.sha256(s.encode()).hexdigest(),'shopping_instruction_excerpts':[{'line':n,'text':l} for n,l in enumerate(s.splitlines(),1) if any(t in l for t in ['einkaufsliste','patches skill','skill_view','two tools'])]}
c=sqlite3.connect('file:'+str(b/'state.db')+'?mode=ro',uri=True);c.execute('pragma query_only=ON');c.execute('BEGIN')
for sid in ['api-839494757132f81d','api-2aa9041d2ee50326','shopping-e2e-20261112-16e6ca313004']:
 r=c.execute('select system_prompt,system_prompt_hash,started_at from sessions where id=?',(sid,)).fetchone();s=r[0] or c.execute('select prompt from system_prompts where hash=?',(r[1],)).fetchone()[0]
 x['sessions'].append({'id':sid,'started_epoch':r[2],'cached_prompt_chars':len(s),'ha_copy_in_cached_prompt':'Vorab geladener Skill einkaufsliste' in s,'shopping_index_and_profile_lines':[{'line':n,'text':l} for n,l in enumerate(s.splitlines(),1) if 'einkaufsliste' in l]})
x['hermes_image']=json.loads(subprocess.check_output(['docker','inspect','hermes-local'],text=True))[0]['Image']
x['health']=json.loads(urllib.request.urlopen('http://127.0.0.1:8642/health',timeout=4).read())
print(json.dumps(x,ensure_ascii=False))
'''
NATIVE_HA = r'''
import asyncio,json,os,websockets
async def main():
 url=os.environ['HOMEASSISTANT_URL'].rstrip('/').replace('https://','wss://').replace('http://','ws://')+'/api/websocket'
 out={}
 async with websockets.connect(url) as ws:
  await ws.recv();await ws.send(json.dumps({'type':'auth','access_token':os.environ['HOMEASSISTANT_TOKEN']}));assert json.loads(await ws.recv())['type']=='auth_ok'
  for i,cmd in enumerate([{'type':'assist_pipeline/pipeline/list'},{'type':'config/entity_registry/get','entity_id':'conversation.local_hermes_hermes_local_ai_agent'}],1):
   await ws.send(json.dumps({'id':i,**cmd}));r=json.loads(await ws.recv());assert r['success'];v=r['result']
   if i==1:out['preferred_pipeline']=v['preferred_pipeline'];out['pipeline']=next(p for p in v['pipelines'] if p['id']==v['preferred_pipeline'])
   else:out['entity']={k:v[k] for k in ['entity_id','config_entry_id','config_subentry_id','platform']}
 print(json.dumps(out))
asyncio.run(main())
'''
SOURCE = r'''
from pathlib import Path
import json,hashlib
b=Path('/opt/hermes');out={}
spec={'agent/skill_commands.py':[(253,282),(353,400),(913,1028)],'agent/system_prompt.py':[(317,341),(749,787)],'gateway/platforms/api_server.py':[(269,291),(2214,2235)],'gateway/platforms/api_server_openai_routes.py':[(712,733),(886,950)],'agent/turn_context.py':[(1424,1432)],'tools/tool_search.py':[(150,162)],'gateway/session_policy.py':[(740,767)]}
for f,ranges in spec.items():
 s=(b/f).read_text();ll=s.splitlines();out[f]={'sha256':hashlib.sha256(s.encode()).hexdigest(),'excerpts':[{'line':n,'text':ll[n-1]} for a,z in ranges for n in range(a,z+1)]}
print(json.dumps(out))
'''
BACKEND = r'''
from pathlib import Path
import json,hashlib
b=Path('/usr/local/lib/python3.12/dist-packages/vllm')
p=next(p for p in Path('/proc').glob('[0-9]*/cmdline') if b'vllm\x00serve' in p.read_bytes())
cmd=p.read_bytes().replace(b'\x00',b' ').decode();g=json.loads(Path('/model/generation_config.json').read_text())
c=json.loads(Path('/model/config.json').read_text())
x={'process_cmdline':cmd,'generation_config':g,'architecture':c.get('architectures'),'model_type':c.get('model_type'),'template_rules':[],'source_hashes':{}}
for f in ['config/model.py','entrypoints/openai/chat_completion/protocol.py','sampling_params.py']:
 q=b/f;x['source_hashes'][f]=hashlib.sha256(q.read_bytes()).hexdigest()
for n,l in enumerate(Path('/model/chat_template.jinja').read_text().splitlines(),1):
 if any(t in l for t in ['enable_thinking','reasoning_effort','preserve_thinking']):x['template_rules'].append({'line':n,'text':l})
print(json.dumps(x))
'''
d={'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ha':run('root@homelab-nuc.lan','python3 -',HA),'ha_native':run('daniel@192.168.50.10','docker exec -i ha-mcp python -',NATIVE_HA),'local':run('daniel@192.168.50.10','sudo -n python3 -',AI),'backend':run('daniel@192.168.50.10','docker exec -i Qwen3.8-27B-Instruct-AutoRound-vLLM python3 -',BACKEND),'installed_source':run('daniel@192.168.50.10','docker exec -i hermes-local python3 -',SOURCE)}
(OUT/'ordinal7-evidence.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'captured_utc':d['captured_utc'],'ha_prompt_chars':d['ha']['prompt_chars'],'ha_prompt_sha256':d['ha']['prompt_sha256'],'auto_load':d['local']['skills_auto_load'],'hermes':d['local']['health'],'output':'ordinal7-evidence.json'},ensure_ascii=False))
