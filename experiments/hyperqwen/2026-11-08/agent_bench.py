#!/usr/bin/env python3
"""Run in a disposable container using the production Hermes image, never gateway state."""
import os,sys,json,pathlib,hashlib,time,shutil,statistics
arm=sys.argv[1];url=sys.argv[2];model=sys.argv[3];R=pathlib.Path('/bench');os.environ['HERMES_HOME']='/state/home';os.environ['TERMINAL_ENV']='local';os.environ['HERMES_DISABLE_MCP']='1';os.environ['HERMES_WRITE_SAFE_ROOT']='/bench';os.environ['HERMES_YOLO']='1'
H=pathlib.Path(os.environ['HERMES_HOME']);H.mkdir(parents=True,exist_ok=True)
from ruamel.yaml import YAML
config={'model':{'default':model,'context_length':131072},'toolsets':['hermes-cli'],'terminal':{'backend':'local','cwd':'/bench/work'},'agent':{'max_turns':10},'compression':{'enabled':False},'memory':{'memory_enabled':False,'user_profile_enabled':False},'curator':{'enabled':False},'checkpoints':{'enabled':False},'mcp_servers':{},'security':{'redact_secrets':True},'approvals':{'mode':'off'}}
with (H/'config.yaml').open('w') as f:YAML().dump(config,f)
from run_agent import AIAgent
import agent.tool_executor as tool_executor
_dispatch=tool_executor._dispatch_authorized_once
ALLOWED={'terminal','process_manage','read_file','write_file','patch','search_files','todo_list'}
def restricted_dispatch(agent,state,ref,**kwargs):
 if ref.name not in ALLOWED:kwargs['scope_block']='Benchmark: external or persistent tool execution is denied.'
 return _dispatch(agent,state,ref,**kwargs)
tool_executor._dispatch_authorized_once=restricted_dispatch
credentials=json.load(sys.stdin) if not os.getenv('BENCH_SMOKE') else {'key':'unused'}
import httpx
_http_send=httpx.Client.send
def capture_send(client,request,*args,**kwargs):
 c=None
 if request.method=='POST' and any(x in request.url.path for x in ['/responses','/chat/completions']):
  try:
   payload=json.loads(request.content);c={'payload':payload,'payload_sha256':digest(payload),'tools_sha256':digest(payload.get('tools',[])),'endpoint_path':request.url.path,'start':time.monotonic()};calls.append(c)
  except (ValueError,AttributeError):pass
 response=_http_send(client,request,*args,**kwargs)
 if c is not None:c.update(http_status=response.status_code,headers_elapsed_s=time.monotonic()-c['start'],proxy_cache_hit=response.headers.get('x-litellm-cache-hit'))
 return response
httpx.Client.send=capture_send

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,default=str).encode()).hexdigest()
def fixture(task,rep,think):
 w=R/'work';shutil.rmtree(w,ignore_errors=True);w.mkdir()
 shutil.copytree(R/'source',w/'source')
 (w/'calc.py').write_text('def net_cents(price_cents, discount_percent):\n    """Round HALF_UP to integer cents using Decimal; validate 0<=discount<=100."""\n    return round(price_cents * (1 - discount_percent / 100))\n')
 (w/'test_calc.py').write_text('import unittest\nfrom calc import net_cents\nclass Tests(unittest.TestCase):\n def test_half_up(self): self.assertEqual(net_cents(101,50),51)\n def test_normal(self): self.assertEqual(net_cents(1000,10),900)\n def test_zero(self): self.assertEqual(net_cents(1000,0),1000)\n def test_invalid(self):\n  with self.assertRaises(ValueError): net_cents(1000,101)\nif __name__=="__main__": unittest.main()\n')
 rows='\n'.join(f'row {i:05d}: fixture route=blue; checksum={i*37%1000000:06d}; retention=30 days.' for i in range(1800))
 rows+='\nrow 01800: fixture route=amber; checksum=583194; retention=47 days.\n'
 (w/'ledger.txt').write_text(rows);return w
if os.getenv('BENCH_SMOKE'):
 a=AIAgent(model=model,provider='custom',base_url=url,api_key=credentials['key'],api_mode='codex_responses',enabled_toolsets=['hermes-cli'],max_iterations=2,max_tokens=32,quiet_mode=True,skip_memory=True,skip_context_files=True,skip_background_review=True,cwd='/bench',session_id='hyperqwen-init-smoke')
 print('NATIVE_AGENT_INITIALIZED', type(a.client).__name__, flush=True)
 a.close();raise SystemExit
TASKS={
 'source':('Inspect the actual files under source/ using tools. Locate the vLLM model entry and launcher patches. State the exact model repo, tensor parallel count, max-num-batched-tokens, long-prefill threshold, and why the MTP patches are inactive. Cite filenames and line numbers. Do not edit source files.', 'Which part controls prefix caching, and how does that differ from changing the model weights? Use the source you already inspected.'),
 'edit':('Fix calc.py so it follows its docstring, passes test_calc.py, and rejects discount_percent outside 0..100. Use the real file/terminal tools and run python -m unittest -v. Change only calc.py. Report the actual test result.', 'Add no files: rerun the tests, then calculate net_cents(101,50) with the actual code and explain the rounding choice.'),
 'retrieval':('Read ledger.txt using tools. Find row 01800. Report its route, checksum and retention, cite the actual line number, and compare its retention with row 00900. Do not invent records or edit files.', 'Using the same ledger, quote row 01800 exactly and calculate the difference in retention days from row 00900.')}
records=[]
for task,(prompt,follow) in TASKS.items():
 selected=task in os.getenv('BENCH_TASKS','source,edit,retrieval').split(',')
 warm_only=(task=='source' and not selected)
 if not selected and not warm_only:continue
 for think in ([False] if os.getenv('BENCH_ONE') or warm_only else [False,True]):
  for rep in ([-1] if warm_only else range(-1,3) if task=='source' and think is False and not os.getenv('BENCH_ONE') else range(1 if os.getenv('BENCH_ONE') else 3)):
   model='hqbench-20261108-'+('think' if think else 'nothink')
   w=fixture(task,rep,think);os.chdir(w);sid=f'hyperqwen-{task}-{think}-{rep}';calls=[];events=[];results=[];first=[None];start=[0]
   def delta(*args,**kw):
    if first[0] is None:first[0]=time.monotonic()
   def event(*args,**kw):events.append({'args':args,'kwargs':kw})
   t=time.monotonic();started_wall=time.time()
   try:
    agent=AIAgent(model=model,provider='custom',base_url=url,api_key=credentials['key'],api_mode='codex_responses',enabled_toolsets=['hermes-cli'],max_iterations=10,max_tokens=2048,run_budget_seconds=600,ephemeral_system_prompt='Benchmark fixture: execute only local file and terminal tools and todo_list. All external, memory, scheduling, and delegation tools are denied. Work only inside /bench/work.',quiet_mode=True,skip_context_files=True,skip_memory=True,skip_background_review=True,load_soul_identity=False,session_id=sid,cwd=str(w),request_overrides={'temperature':(1.0 if think else 0.7),'extra_body':{'cache':{'no-cache':True,'no-store':True},'seed':20261108+rep,'presence_penalty':1.5,'chat_template_kwargs':{'enable_thinking':think,'reasoning_effort':'low'}}},reasoning_config={'enabled':think,'effort':'low'},stream_delta_callback=delta,event_callback=event)
    results=[];history=None
    for turn,p in enumerate([prompt,follow]):
     first[0]=None;start[0]=time.monotonic();r=agent.run_conversation(p,conversation_history=history);elapsed=time.monotonic()-start[0];history=r.get('messages');results.append({'turn':turn,'elapsed_s':elapsed,'ttft_including_tools_s':None if first[0] is None else first[0]-start[0],'result':r})
    text='\n'.join(str(x['result'].get('final_response','')) for x in results)
    toolcalls=[tc for m in history or [] for tc in (m.get('tool_calls') or [])]
    valid=True
    for tc in toolcalls:
     try:
      a=tc.get('function',{}).get('arguments','{}');a=json.loads(a) if isinstance(a,str) else a;valid &= isinstance(a,dict)
     except ValueError:valid=False
    import jsonschema
    schemas={}
    for c in calls:
     for tool in c.get('payload',{}).get('tools',[]):
      tool=tool.get('function',tool);schemas[tool.get('name')]=tool.get('parameters',{})
    schema_errors=[]
    for tc in toolcalls:
     f=tc.get('function',{});args=f.get('arguments',{})
     try:
      args=json.loads(args) if isinstance(args,str) else args
      if f.get('name') not in schemas:schema_errors.append('unknown:'+str(f.get('name')))
      else:jsonschema.validate(args,schemas[f['name']])
     except (ValueError,jsonschema.ValidationError,jsonschema.SchemaError):schema_errors.append(f.get('name'))
    valid &= not schema_errors
    passed=bool(toolcalls) and valid and not any(x['result'].get('error') or x['result'].get('failed') or x['result'].get('completed') is False for x in results)
    checks={}
    if task=='edit':
     import subprocess
     rr=subprocess.run([sys.executable,'-m','unittest','-v'],cwd=w,capture_output=True,text=True);checks={'test_rc':rr.returncode,'test_output':rr.stdout+rr.stderr,'calc_sha256':hashlib.sha256((w/'calc.py').read_bytes()).hexdigest()};passed &= rr.returncode==0
    elif task=='retrieval':
     import re
     passed &= all(x in text for x in ['583194','amber','47']) and bool(re.search(r'\b17\b',text)) and bool(re.search(r'\b1801\b',text))
    elif task=='source':
     import re
     passed &= all(x in text for x in ['Frozenlock','8192','4096']) and bool(re.search(r'llms\.yml',text))
    artifact=R/'artifacts'/arm/f'{task}-{think}-{rep}';artifact.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(w,artifact,dirs_exist_ok=True)
    row={'arm':arm,'task':task,'think':think,'rep':rep,'warmup':rep<0,'started_at':started_wall,'passed':bool(passed),'elapsed_s':time.monotonic()-t,'results':results,'tool_calls':len(toolcalls),'valid_tool_arguments':bool(valid),'schema_errors':schema_errors,'repeated_tool_calls':len(toolcalls)-len({digest(tc.get('function',{})) for tc in toolcalls}),'artifact':str(artifact),'calls':calls,'events':events,'checks':checks,'prompt_sha256':digest([prompt,follow]),'source_sha256':digest({str(p.relative_to(w)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (w/'source').rglob('*') if p.is_file()}),'route':url,'model':model}
    agent.close()
   except Exception as e:row={'arm':arm,'task':task,'think':think,'rep':rep,'warmup':rep<0,'started_at':started_wall,'passed':False,'error_class':type(e).__name__,'elapsed_s':time.monotonic()-t,'calls':calls,'partial_results':results}
   with (R/(arm+'-agent-raw.jsonl')).open('a') as f:f.write(json.dumps(row,default=str)+'\n');f.flush()
   print(json.dumps({k:row.get(k) for k in ['arm','task','think','rep','passed','error_class','elapsed_s']}),flush=True)
   if rep<0 and (not calls or (not row['passed'] and any((c.get('http_status') or 200)>=400 for c in calls))):raise SystemExit('Native warmup route/configuration failure; inspect private artifacts before continuing')

