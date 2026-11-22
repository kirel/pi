#!/usr/bin/env python3
"""Explicitly authorized ONE real add + cleanup. Not a general benchmark; do not rerun unasked."""
import pathlib,json,subprocess,sys
if "--execute-authorized-trial" not in sys.argv:
 raise SystemExit("Archived mutating trial: a new explicit authorization is required. Use e2e_calculate.py for read-only recalculation.")
ROOT=pathlib.Path(__file__).resolve().parents[3]
helper=(ROOT/'scripts/benchmark_shopping_mcp.py').read_text().split('def normalized(')[0]
child=helper+r'''
import uuid,datetime,socket,pathlib
nonce=uuid.uuid4().hex[:12];name='Hermes-Latenztest-'+nonce
sid='shopping-e2e-20261112-'+nonce
description='TEST, NICHT KAUFEN. Synthetischer Latenztest.'
r=CONFIG;m=MCP(r['url'],r['headers'].pop('x-litellm-api-key'));m.headers.update(r['headers'])
m.rpc('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'authorized-shopping-e2e','version':'1'}})
env={}
for line in pathlib.Path('/opt/data/.env').read_text().splitlines():
 if '=' in line and not line.startswith('#'):
  k,v=line.split('=',1);env[k]=v.strip().strip('"').strip("'")
key=os.environ.get('API_SERVER_KEY') or env.get('API_SERVER_KEY') or env.get('LITELLM_API_KEY')
headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','X-Hermes-Session-Key':sid}
def api(path,body=None,idem=None,timeout=180):
 h=dict(headers)
 if idem:h['Idempotency-Key']=idem
 req=urllib.request.Request('http://127.0.0.1:8642'+path,data=json.dumps(body).encode() if body is not None else None,headers=h)
 return urllib.request.urlopen(req,timeout=timeout)
def tasks():
 out=[];cursor=None;seen=set()
 while True:
  args={'projectId':PROJECT,'responsibleUserFiltering':'all','limit':100}
  if cursor:args['cursor']=cursor
  d,_=m.call('todoist-find-tasks',args);out+=d['tasks']
  if not d['hasMore']:break
  cursor=d.get('nextCursor');assert cursor and cursor not in seen;seen.add(cursor)
 assert all(t['projectId']==PROJECT for t in out)
 return out
def owned(ts):return [t for t in ts if nonce in t.get('content','') or nonce in t.get('description','')]
def fingerprint(ts):return {t['id']:json.dumps(t,sort_keys=True) for t in ts if nonce not in t.get('content','') and nonce not in t.get('description','')}
turns=[];created=[];fallback=[];errors=[];active=None
result={'nonce':nonce,'synthetic_name':name,'session_id':sid,'project_id':PROJECT,'description':description,'turns':turns,'created':created,'fallback_cleanup':fallback,'errors':errors}
def emit(event,**kw):print(json.dumps({'event':event,**kw}),flush=True)
def turn(kind,text):
 global active
 start=time.time();mono=time.perf_counter();row={'kind':kind,'client_start_epoch':start,'events':[]};turns.append(row)
 with api('/v1/runs',{'model':'hermes-local','session_id':sid,'input':text},sid+'-'+kind) as resp:
  accepted=json.load(resp);row['admission_s']=time.perf_counter()-mono
 active=accepted['run_id'];row['run_id']=active;emit('run_accepted',kind=kind,run_id=active,session_id=sid)
 with api('/v1/runs/'+active+'/events') as resp:
  for line in resp:
   if not line.startswith(b'data:'):continue
   e=json.loads(line[5:]);typ=e.get('type') or e.get('event') or ''
   if typ.startswith(('tool.','run.','approval.')):
    safe={k:e[k] for k in ['type','event','seq','timestamp','tool','duration','error','tool_call_id'] if k in e and (k!='error' or isinstance(e[k],bool))}
    safe['client_elapsed_s']=time.perf_counter()-mono;row['events'].append(safe)
    if typ.startswith('tool.'):emit('tool_progress',kind=kind,tool=e.get('tool'),phase=typ,elapsed_s=safe['client_elapsed_s'])
   if typ.startswith('approval.'):
    raise RuntimeError('Unexpected approval; no automatic approval submitted')
   if typ in ('run.completed','run.failed','run.cancelled','run.interrupted'):
    row['e2e_s']=time.perf_counter()-mono;row['client_end_epoch']=time.time();row['terminal_event']=typ
    row['final_chars']=len(e.get('output') or '');row['usage']=e.get('usage');break
 with api('/v1/runs/'+active) as resp:status=json.load(resp)
 row['status']=status['status'];row['server_created_at']=status.get('created_at');row['server_updated_at']=status.get('updated_at')
 row['final_chars']=len(status.get('output') or '');row['runtime']=status.get('runtime')
 active=None
 emit('run_finished',kind=kind,e2e_s=row.get('e2e_s'),status=row['status'])
 assert row['status']=='completed', 'Agent run did not complete'
 return row
baseline=tasks();base=fingerprint(baseline);assert not owned(baseline)
sections,_=m.call('todoist-find-sections',{'projectId':PROJECT});ss=sections['sections'];assert ss
section=next((s for s in ss if s['name']=='Woanders'),ss[0])
result['section_id']=section['id'];result['baseline_count']=len(baseline)
emit('baseline_recorded',nonce=nonce,session_id=sid,baseline_count=len(baseline))
try:
 turn('add',f'Füge bitte genau einen neuen Testeintrag zu unserer gemeinsamen Todoist-Einkaufsliste hinzu. Der Produktname soll exakt und unverändert "{name}" lauten, die Beschreibung exakt "{description}". Verwende den bereits vorhandenen Abschnitt "{section["name"]}". Es ist ausdrücklich nur ein Test, kein echter Einkauf. Ändere sonst keine Einträge und lege keinen Abschnitt an.')
 state=tasks();tests=owned(state)
 for t in tests:created.append({'id':t['id'],'project_id':t['projectId'],'content':t['content'],'description':t.get('description',''),'section_id':t.get('sectionId')})
 exact=len(tests)==1 and tests[0]['content']==name and tests[0].get('description','')==description and tests[0].get('sectionId')==section['id']
 result['independent_add_readback_exact']=exact
 emit('add_independent_readback',exact=exact,task_ids=[t['id'] for t in tests])
 assert exact,'Add did not produce exactly the requested synthetic item'
 turn('cleanup',f'Erledige jetzt bitte ausschließlich unseren eben angelegten Testeintrag "{name}" mit der Todoist-ID {tests[0]["id"]}. Dieser Test ist beendet. Keine anderen Einträge ändern oder erledigen.')
except Exception as exc:
 errors.append(type(exc).__name__);emit('controlled_error',error_type=type(exc).__name__)
finally:
 if active:
  # Stop only this owned test run before fallback cleanup; never replay add.
  try:
   with api('/v1/runs/'+active+'/stop',{},timeout=15) as resp:resp.read()
   for i in range(30):
    with api('/v1/runs/'+active,timeout=10) as resp:s=json.load(resp)
    if s['status'] in ('completed','failed','cancelled','interrupted'):break
    time.sleep(1)
   else:raise RuntimeError('Test run still active; cleanup requires follow-up')
   time.sleep(2)
  except Exception as exc:errors.append('stop:'+type(exc).__name__)
 # Independent authoritative project read on all paths, scoped cleanup only new exact nonce IDs.
 remaining=owned(tasks())
 if remaining:
  assert all(t['id'] not in base and t['projectId']==PROJECT and t['content']==name for t in remaining)
  for t in remaining:
   if not any(x['id']==t['id'] for x in created):created.append({'id':t['id'],'project_id':PROJECT,'content':name,'description':t.get('description',''),'section_id':t.get('sectionId')})
  ids=[t['id'] for t in remaining]
  d,_=m.call('todoist-complete-tasks',{'ids':ids});fallback.extend(ids)
  emit('fallback_cleanup',task_ids=ids)
 final=tasks();result['cleanup_verified']=not owned(final) and not any(t['id'] in {x['id'] for x in created} for t in final)
 finalfp=fingerprint(final);result['non_test_added_ids']=sorted(set(finalfp)-set(base));result['non_test_removed_ids']=sorted(set(base)-set(finalfp));result['non_test_changed_ids']=sorted(k for k in base.keys()&finalfp.keys() if base[k]!=finalfp[k])
 result['non_test_unchanged']=base==finalfp
 result['final_count']=len(final);result['finished_epoch']=time.time()
 emit('trial_result',result=result)
 assert result['cleanup_verified'],'Cleanup not independently verified'
'''
parent='''import pathlib,yaml,json,re,subprocess
p=pathlib.Path('/opt/hermes-agents/local/data');c=yaml.safe_load((p/'config.yaml').read_text())['mcp_servers']['litellm_remote']
env={}
for line in (p/'.env').read_text().splitlines():
 if '=' in line and not line.startswith('#'):
  k,v=line.split('=',1);env[k]=v.strip().strip('"').strip("'")
c={'url':c['url'],'headers':{k:re.sub(r'\\$\\{([^}]+)\\}',lambda m:env[m[1]],v) for k,v in c['headers'].items()}}
source='CONFIG='+repr(c)+'\\n'+CHILD
p=subprocess.Popen(['docker','exec','-i','hermes-local','python3','-u','-'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
p.stdin.write(source);p.stdin.close()
for line in p.stdout:print(line,end='',flush=True)
p.wait()
if p.returncode:raise SystemExit('Trial process failed; stderr withheld, inspect sanitized result and prioritize cleanup')
'''.replace('CHILD',repr(child))
p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','sudo -n python3 -u -'],input=parent,text=True)
raise SystemExit(p.returncode)
