#!/usr/bin/env python3
"""Read-only telemetry collection for the already completed, cleaned-up single trial."""
import json,pathlib,subprocess
p=pathlib.Path(__file__).resolve().parent
trial=next(json.loads(x)['result'] for x in (p/'e2e-trial.jsonl').read_text().splitlines() if json.loads(x)['event']=='trial_result')
assert trial['cleanup_verified']
remote=r"""
import sqlite3,subprocess,json,pathlib
cfg=CONFIG
sid=cfg['session_id'];db=sqlite3.connect('file:/opt/hermes-agents/local/data/state.db?mode=ro',uri=True);db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
s=db.execute('select id,source,model,input_tokens,output_tokens,cache_read_tokens,reasoning_tokens,api_call_count from sessions where id=?',(sid,)).fetchone()
ms=[]
for r in db.execute('select id,role,timestamp,tool_name,tool_calls,content,reasoning_content,finish_reason from messages where session_id=? order by id',(sid,)):
 r=dict(r);r['content_chars']=len(r.pop('content') or '');r['reasoning_present']=bool(r.pop('reasoning_content'));tc=json.loads(r.pop('tool_calls') or '[]');r['tool_names']=[x.get('function',{}).get('name') for x in tc];ms.append(r)
a=min(t['client_start_epoch'] for t in cfg['turns']);b=max(t['client_end_epoch'] for t in cfg['turns'])
sql='''BEGIN READ ONLY;SET LOCAL statement_timeout='10s';SELECT row_to_json(t) FROM (
SELECT request_id,extract(epoch from "startTime") AS start,extract(epoch from "endTime") AS stop,
extract(epoch from "completionStartTime") AS completion_start,model,model_group,api_base,session_id,status,prompt_tokens,completion_tokens,
metadata->>'attempted_retries' AS retries,metadata->>'attempted_fallbacks' AS fallbacks,
metadata->'usage_object'->'prompt_tokens_details' AS prompt_details,
metadata->'usage_object'->'completion_tokens_details' AS completion_details
FROM "LiteLLM_SpendLogs" WHERE "startTime">=to_timestamp(%s) AND "endTime"<=to_timestamp(%s)
AND model_group='home-hermes' AND metadata->>'user_api_key_alias'='hermes-ailab-local'
ORDER BY "startTime")t;ROLLBACK;'''%(a-.1,b+.1)
r=subprocess.run(['docker','exec','-i','litellm-postgres','psql','-U','litellm','-d','litellm','-At'],input=sql,text=True,capture_output=True,check=True)
llm=[json.loads(x) for x in r.stdout.splitlines() if x.startswith('{')]
backend=json.loads(subprocess.check_output(['docker','inspect','Qwen3.8-27B-Instruct-AutoRound-vLLM'],text=True))[0]
print(json.dumps({'session':dict(s),'messages':ms,'llm':llm,'backend':{'image':backend['Config']['Image'],'id':backend['Id'],'started':backend['State']['StartedAt']}}))
""".replace('CONFIG',repr(trial))
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','sudo -n python3 -'],input=remote,capture_output=True,text=True,check=True)
d=json.loads(r.stdout);(p/'e2e-telemetry.json').write_text(json.dumps(d,indent=2)+'\n')
print(json.dumps({'session':d['session'],'messages':len(d['messages']),'llm_calls':len(d['llm']),'backend':d['backend']}))
