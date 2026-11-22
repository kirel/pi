#!/usr/bin/env python3
"""Read-only source/recorded-fixture metadata, sanitized before leaving AI Lab."""
import pathlib,subprocess,json
p=pathlib.Path(__file__).resolve().parent
remote=r'''
import pathlib,subprocess,json,sqlite3,ast,re,yaml,urllib.request
base=pathlib.Path('/opt/hermes-agents/local/data');d=sqlite3.connect('file:'+str(base/'state.db')+'?mode=ro',uri=True);d.row_factory=sqlite3.Row;d.execute('PRAGMA query_only=ON')
sid='shopping-e2e-20261112-16e6ca313004';out={'session_id':sid,'calls':[],'results':[],'skills':{}}
for row in d.execute('select id,role,tool_calls,tool_name,content from messages where session_id=? order by id',(sid,)):
 r=dict(row);tc=r['tool_calls'];c=r['content'] or ''
 if tc:out['calls'].append({'message_id':r['id'],'calls':json.loads(tc)})
 if r['role']=='tool' and r['tool_name']=='skill_view':
  z=json.loads(c);file=pathlib.Path('/home/daniel/projects/agent-skills/skills/family/einkaufsliste/SKILL.md') if z['name']=='einkaufsliste' else base/'skills/einkaufsliste-patches/SKILL.md'
  out['skills'][z['name']]={'loaded_message_id':r['id'],'path':str(file),'loaded_content':z['content'],'current_equals_loaded':file.read_text()==z['content'],'description':z['description']}
 if r['role']=='tool' and r['tool_name']=='tool_search':out['discovery']=json.loads(c)
 if r['role']=='tool' and 'shopping' in (r['tool_name'] or ''):
  try:z=json.loads(c)
  except Exception:z=ast.literal_eval(c[c.index('{'):c.rindex('}')+1])
  def walk(z,depth=0):
   if depth>8:return
   if isinstance(z,str):
    for parser in (json.loads,ast.literal_eval):
     try:walk(parser(z),depth+1);break
     except Exception:pass
   elif isinstance(z,dict):
    if 'request_id' in z:out['results'].append({'message_id':r['id'],'raw_chars':len(c),'compact_json_chars':len(json.dumps(z,ensure_ascii=False,separators=(',',':'))),'request_id':z['request_id'],'complete':z.get('complete'),'verified':z.get('verified'),'tasks_count':len(z.get('tasks',[])),'sections_count':len(z.get('sections',[])),'results':[{'index':v.get('index'),'action':v.get('action'),'id':v.get('id'),'status':v.get('status')} for v in z.get('results',[])]})
    for v in z.values():walk(v,depth+1)
   elif isinstance(z,list):
    for v in z:walk(v,depth+1)
  walk(z)
s=d.execute('select system_prompt,system_prompt_hash from sessions where id=?',(sid,)).fetchone();prompt=s[0] or d.execute('select prompt from system_prompts where hash=?',(s[1],)).fetchone()[0]
out['prompt_chars']=len(prompt);out['shopping_index_and_local_rule']=[l for l in prompt.splitlines() if 'einkaufsliste' in l]
out['canonical_repo_head']=subprocess.check_output(['git','-C','/home/daniel/projects/agent-skills','rev-parse','HEAD'],text=True).strip();out['canonical_skill_dirty']=bool(subprocess.check_output(['git','-C','/home/daniel/projects/agent-skills','status','--short','--','skills/family/einkaufsliste'],text=True))
c=yaml.safe_load((base/'config.yaml').read_text());out['hermes_model']={k:v for k,v in c['model'].items() if k in ['default','provider','context_length']}
proxy=yaml.safe_load(pathlib.Path('/home/daniel/config/litellm/config.yaml').read_text());out['gateway_model_entries']=[]
for e in proxy.get('model_list',[]):
 if 'Qwen3.8-27B-Instruct-AutoRound-vLLM' in e.get('model_name','') or e.get('model_name')=='home-hermes':
  x=e.get('litellm_params',{});out['gateway_model_entries'].append({'name':e['model_name'],'params':{k:x[k] for k in ['model','api_base','temperature','top_p','presence_penalty','extra_body','max_tokens','use_chat_completions_api'] if k in x}})
b=json.loads(subprocess.check_output(['docker','inspect','Qwen3.8-27B-Instruct-AutoRound-vLLM'],text=True))[0];env=dict(e.split('=',1) for e in b['Config']['Env']);out['backend']={'image':b['Config']['Image'],'image_id':b['Image'],'started':b['State']['StartedAt'],'params':{k:env[k] for k in ['MODEL','DRAFT','SPEC','CTX','DFLASH_TOKENS','MAX_SEQS','MAX_LEN','KV_MEM','PREFIX_CACHE','INT8_ACT','EXTRA_ARGS'] if k in env}}
n=json.loads(subprocess.check_output(['docker','inspect','llama-swap'],text=True))[0];ip=next(v['IPAddress'] for v in n['NetworkSettings']['Networks'].values() if v.get('IPAddress'))
try:
 raw=urllib.request.urlopen('http://'+ip+':'+env['PORT']+'/metrics',timeout=5).read().decode()
 out['metrics']=[l for l in raw.splitlines() if not l.startswith('#') and any(k in l for k in ['spec_decode_num_drafts_total','spec_decode_num_draft_tokens_total','spec_decode_num_accepted_tokens_total','num_requests_running{','num_requests_waiting{','vllm:prefix_cache_hits_total','vllm:prefix_cache_queries_total'])]
except Exception as e:out['metrics_error']=type(e).__name__
logs=subprocess.check_output(['docker','logs','--since','2026-11-12T21:35:04Z','--until','2026-11-12T21:35:45Z','Qwen3.8-27B-Instruct-AutoRound-vLLM'],stderr=subprocess.STDOUT,text=True);out['periodic_speculation_logs']=[l for l in logs.splitlines() if 'SpecDecoding metrics:' in l]
print(json.dumps(out,ensure_ascii=False))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','sudo -n python3 -'],input=remote,text=True,capture_output=True,check=True)
out=json.loads(r.stdout);(p/'optimization-evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
for name,s in out['skills'].items():(p/('loaded-'+name+'.md')).write_text(s['loaded_content'])
print(json.dumps({'skill_names':list(out['skills']),'results':out['results'],'live_backend':out['backend'],'live_model_entries':out['gateway_model_entries']},ensure_ascii=False))
