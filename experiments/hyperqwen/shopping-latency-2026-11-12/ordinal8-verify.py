#!/usr/bin/env python3
"""Read-only actual HA no-op session/prefix and invariant verification."""
import pathlib,json,subprocess,ast
p=pathlib.Path(__file__).resolve().parent
trial=json.loads((p/'ordinal8-noop-result.json').read_text());config=json.loads((p/'ordinal8-local-result.json').read_text())
remote=r'''
import pathlib,json,sqlite3,hashlib,subprocess,copy,yaml,urllib.request
cfg=CONFIG;trial=TRIAL
b=pathlib.Path('/opt/hermes-agents/local/data');c=sqlite3.connect('file:'+str(b/'state.db')+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;c.execute('pragma query_only=ON');c.execute('BEGIN')
rows=c.execute("select session_id,id from messages where timestamp>=? and role='user' and instr(content,?)>0",(trial['start_epoch']-1,trial['marker'])).fetchall();assert len(rows)==1,'no unique fresh session'
sid=rows[0]['session_id'];s=c.execute('select * from sessions where id=?',(sid,)).fetchone();prompt=s['system_prompt'] or c.execute('select prompt from system_prompts where hash=?',(s['system_prompt_hash'],)).fetchone()[0]
files={'einkaufsliste':pathlib.Path('/home/daniel/projects/agent-skills/skills/family/einkaufsliste/SKILL.md'),'einkaufsliste-patches':b/'skills/einkaufsliste-patches/SKILL.md'}
counts={k:prompt.count(f.read_text().strip()) for k,f in files.items()}
assert all(v==1 for v in counts.values()),counts
assert 'Erfolgreiches natives skills.auto_load zählt als geladen' in prompt,'stale USER snapshot'
assert 'einkaufsliste-patches (skill_view)' not in prompt,'old mandatory reload rule remains'
assert 'Vorab geladener Skill einkaufsliste' not in prompt
ms=[dict(v) for v in c.execute('select id,role,tool_name,tool_calls from messages where session_id=? order by id',(sid,))]
tools=[tc.get('function',{}).get('name') for m in ms for tc in json.loads(m.get('tool_calls') or '[]')]
assert not tools and not any(m['role']=='tool' for m in ms),'no-op unexpectedly used tools'
final=c.execute("select content from messages where session_id=? and role='assistant' order by id desc limit 1",(sid,)).fetchone()[0];assert final.strip()=='PRÜFUNG OK'
live=yaml.safe_load((b/'config.yaml').read_text());original=yaml.safe_load(pathlib.Path(cfg['backup'],'config.yaml').read_text());x=copy.deepcopy(live);x['skills'].pop('auto_load',None);o=copy.deepcopy(original);o['skills'].pop('auto_load',None);assert x==o
hashes={f:hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest() for f in cfg['immutable_hashes']};assert hashes==cfg['immutable_hashes']
ids=subprocess.check_output(['docker','ps','-q'],text=True).split();ds=json.loads(subprocess.check_output(['docker','inspect',*ids],text=True));now={v['Name'].lstrip('/'):{'id':v['Id'],'image':v['Image'],'started':v['State']['StartedAt'],'mounts_hash':hashlib.sha256(json.dumps(v['Mounts'],sort_keys=True,separators=(',',':')).encode()).hexdigest()} for v in ds};assert now==cfg['containers_before']
health=json.loads(urllib.request.urlopen('http://127.0.0.1:8642/health',timeout=4).read());assert health['status']=='ok'
# Read-only telemetry only inside this no-op's exact wall-clock interval.
sql="""BEGIN READ ONLY;SET LOCAL statement_timeout='8s';SELECT row_to_json(t) FROM (SELECT request_id,model,model_group,api_base,status,prompt_tokens,completion_tokens,metadata->'usage_object'->'completion_tokens_details' AS completion_details,extract(epoch from \"endTime\"-\"startTime\") AS seconds FROM \"LiteLLM_SpendLogs\" WHERE \"startTime\">=to_timestamp(%s) AND \"endTime\"<=to_timestamp(%s) AND metadata->>'user_api_key_alias'='hermes-ailab-local')t;ROLLBACK;"""%(trial['start_epoch']-.1,trial['stop_epoch']+.1)
r=subprocess.run(['docker','exec','-i','litellm-postgres','psql','-U','litellm','-d','litellm','-At'],input=sql,text=True,capture_output=True,check=True);llm=[json.loads(l) for l in r.stdout.splitlines() if l.startswith('{')]
print(json.dumps({'session_id':sid,'message_ids':[m['id'] for m in ms],'api_call_count':s['api_call_count'],'full_prefix_chars':len(prompt),'full_prefix_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'canonical_full_skill_occurrences':counts,'new_local_rule_in_actual_prefix':True,'old_reload_rule_absent':True,'tool_calls':tools,'assistant_exact_noop_response':True,'autoload':live['skills']['auto_load'],'all_other_local_config_values_unchanged':True,'model_gateway_and_canonical_hashes_unchanged':True,'containers_and_mounts_unchanged':True,'container_count':len(now),'health':health,'llm':llm},ensure_ascii=False))
'''.replace('CONFIG',repr(config)).replace('TRIAL',repr(trial))
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','sudo -n python3 -'],input=remote,text=True,capture_output=True)
if r.returncode:print(r.stderr);raise SystemExit(r.returncode)
j=json.loads(r.stdout)
# Reuse the already proven native HA read, never run ordinal7-probe's top level.
tree=ast.parse((p/'ordinal7-probe.py').read_text())
ha_source=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='NATIVE_HA' for t in n.targets))
ha_source=ha_source.replace("'config_subentry_id','platform'", "'config_subentry_id','platform','options','disabled_by','hidden_by'")
hr=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','docker exec -i ha-mcp python -'],input=ha_source,text=True,capture_output=True,check=True)
h=json.loads(hr.stdout);old=json.loads((p/'ordinal7-evidence.json').read_text())['ha_native']
assert h['preferred_pipeline']==old['preferred_pipeline'] and h['pipeline']==old['pipeline']
assert all(h['entity'][k]==v for k,v in old['entity'].items())
assert h['entity']['options']=={'cloud.google_assistant':{'should_expose':False},'conversation':{'should_expose':False}}
j['ha_native']=h;j['ha_pipeline_agent_and_exposure_unchanged']=True
(p/'ordinal8-verification.json').write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n');print(json.dumps(j,ensure_ascii=False))
