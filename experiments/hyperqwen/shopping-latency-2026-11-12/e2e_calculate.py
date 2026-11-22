#!/usr/bin/env python3
"""Recalculate the completed trial locally. No network or shopping operations."""
import pathlib,json,csv
p=pathlib.Path(__file__).resolve().parent
trial=next(json.loads(x)['result'] for x in (p/'e2e-trial.jsonl').read_text().splitlines() if json.loads(x)['event']=='trial_result')
d=json.loads((p/'e2e-telemetry.json').read_text())
assert trial['cleanup_verified'] and trial['independent_add_readback_exact'] and trial['non_test_unchanged']
assert trial['baseline_count']==trial['final_count']
assert not trial['fallback_cleanup'] and not trial['errors'] and len(trial['created'])==1
rows=[];details={}
for t in trial['turns']:
 a,b=t['client_start_epoch'],t['client_end_epoch'];ls=[x for x in d['llm'] if a<=x['start']<=x['stop']<=b]
 starts={};spans=[]
 for e in t['events']:
  if e.get('event')=='tool.started':starts[e['tool_call_id']]=e
  if e.get('event')=='tool.completed':
   s=starts.pop(e['tool_call_id']);assert not e.get('error')
   spans.append({'tool':s['tool'],'start':s['timestamp'],'stop':e['timestamp'],'seconds':e['timestamp']-s['timestamp'],'call_id':e['tool_call_id']})
 assert not starts
 merged=[]
 for s in sorted(spans,key=lambda x:x['start']):
  if merged and s['start']<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],s['stop'])
  else:merged.append([s['start'],s['stop']])
 llm=sum(x['stop']-x['start'] for x in ls);tools=sum(y-x for x,y in merged)
 messages=[m for m in d['messages'] if a<=m['timestamp']<=b and m['role']!='session_meta']
 rounds=sum(m['role']=='assistant' and bool(m['tool_names']) for m in messages)
 assert len(ls)==rounds+1
 assert sum(x['prompt_tokens'] for x in ls)==t['usage']['input_tokens']
 assert sum(x['completion_tokens'] for x in ls)==t['usage']['output_tokens']
 assert all(x['status']=='success' and str(x['retries'])=='0' and str(x['fallbacks'])=='0' for x in ls)
 assert all('27B-Instruct-AutoRound' in x['model'] for x in ls)
 row={'phase':t['kind'],'run_id':t['run_id'],'e2e_s':t['e2e_s'],'llm_calls':len(ls),'llm_wait_s':llm,'llm_share_percent':100*llm/t['e2e_s'],'tool_rounds':rounds,'tool_calls':len(spans),'tool_union_s':tools,'shopping_tool_s':sum(s['seconds'] for s in spans if 'shopping' in s['tool']),'other_s':t['e2e_s']-llm-tools,'prompt_tokens':sum(x['prompt_tokens'] for x in ls),'cached_prompt_tokens':sum((x['prompt_details'] or {}).get('cached_tokens',0) or 0 for x in ls),'output_tokens':sum(x['completion_tokens'] for x in ls),'reasoning_tokens':sum((x['completion_details'] or {}).get('reasoning_tokens',0) or 0 for x in ls),'prompt_min':min(x['prompt_tokens'] for x in ls),'prompt_max':max(x['prompt_tokens'] for x in ls)}
 assert row['other_s']>=0
 rows.append(row);details[t['kind']]={'tools':spans,'request_ids':[x['request_id'] for x in ls],'message_ids':[m['id'] for m in messages]}
assert sum(r['llm_calls'] for r in rows)==d['session']['api_call_count']==8
assert sum(r['cached_prompt_tokens'] for r in rows)==d['session']['cache_read_tokens']
summary={'session_id':trial['session_id'],'created_task':trial['created'][0],'cleanup_verified':True,'non_test_unchanged':True,'baseline_and_final_count':trial['baseline_count'],'rows':rows,'details':details,'two_native_turns_s':sum(r['e2e_s'] for r in rows),'first_request_to_cleanup_final_s':trial['turns'][-1]['client_end_epoch']-trial['turns'][0]['client_start_epoch'],'first_request_to_independent_cleanup_verification_s':trial['finished_epoch']-trial['turns'][0]['client_start_epoch']}
(p/'e2e-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
with (p/'e2e-observations.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for r in rows:print(json.dumps(r))
