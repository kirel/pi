#!/usr/bin/env python3
"""Default: recalculate sanitized CSV. --collect: repeat bounded, read-only SSH extraction."""
import csv, json, pathlib, statistics, subprocess, sys, collections
ROOT = pathlib.Path(__file__).resolve().parent
REMOTE = r'''
import sqlite3,json,datetime,subprocess,re,collections
a="2026-10-17"; b="2026-11-13"
d=sqlite3.connect("file:/opt/hermes-agents/local/data/state.db?mode=ro",uri=True)
d.row_factory=sqlite3.Row
d.execute("PRAGMA query_only=ON");d.execute("BEGIN")
sql="""BEGIN READ ONLY; SET LOCAL statement_timeout='10s';
SELECT row_to_json(t) FROM (
SELECT request_id,extract(epoch from "startTime") AS start,extract(epoch from "endTime") AS stop,
extract(epoch from "completionStartTime") AS first,model,api_base,prompt_tokens,completion_tokens,status,
metadata->>'attempted_retries' AS retries, metadata->>'attempted_fallbacks' AS fallbacks
FROM "LiteLLM_SpendLogs" WHERE "startTime">='2026-10-17' AND "startTime"<'2026-11-13'
AND model_group='home-hermes' AND metadata->>'user_api_key_alias'='hermes-ailab-local'
) t; ROLLBACK;"""
p=subprocess.run(["docker","exec","-i","litellm-postgres","psql","-U","litellm","-d","litellm","-At"],input=sql,text=True,capture_output=True,check=True)
llm=[json.loads(x) for x in p.stdout.splitlines() if x.startswith("{")]
ids=[r[0] for r in d.execute("""select distinct m.session_id from messages m join sessions s on s.id=m.session_id
where m.timestamp>=strftime('%s',?) and m.timestamp<strftime('%s',?)
and s.source in ('api_server','desktop') and s.model='home-hermes'
and (m.tool_name like '%shopping%' or m.tool_name like '%todoist%')""",(a,b))]
ids.append('api-3892a601dd9de750')
for sid in ids:
 s=d.execute("select source from sessions where id=?",(sid,)).fetchone()[0]
 ms=[dict(r) for r in d.execute("select * from messages where session_id=? order by id",(sid,))]
 # Segment at final assistant replies; consecutive initial user context is kept together.
 groups=[];g=[]
 for m in ms:
  if m['role']=='session_meta':continue
  g.append(m)
  if m['role']=='assistant' and not m['tool_calls'] and m['content']:
   groups.append(g);g=[]
 for g in groups:
  ts=[m for m in g if m['role']=='tool']
  shop=[m for m in ts if re.search('shopping|todoist',m['tool_name'] or '')]
  if not shop and sid!='api-3892a601dd9de750':continue
  users=[m for m in g if m['role']=='user']
  if not users:continue
  u=users[0];f=g[-1];start=u['timestamp'];stop=f['timestamp']
  ls=sorted([x for x in llm if start-.5<=x['start'] and x['stop']<=stop+.5],key=lambda x:x['start'])
  tools=[m['tool_name'] for m in shop]
  task='apply' if any('apply' in x or 'add_tasks' in x for x in tools) else 'snapshot_only'
  # Keep personal arguments on host; emit operation type/count only.
  ops=collections.Counter()
  def walk(o):
   if isinstance(o,dict):
    for k,v in o.items():
     if k in ('op','operation','type','action') and isinstance(v,str) and v in ('add','complete','remove','update','delete'):ops[v]+=1
     walk(v)
   elif isinstance(o,list):
    for v in o:walk(v)
   elif isinstance(o,str):
    try:walk(json.loads(o))
    except (ValueError,TypeError):pass
  for m in g:
   if m['tool_calls']:walk(json.loads(m['tool_calls']))
  spans=[];shspans=[];tool_details=[]
  # Assistant timestamp -> last tool result in a contiguous tool batch.
  for i,m in enumerate(g):
   if m['role']=='assistant' and m['tool_calls']:
    batch=[]
    for n in g[i+1:]:
     if n['role']!='tool':break
     batch.append(n)
    if batch:
     span=max(n['timestamp'] for n in batch)-m['timestamp'];spans.append(span)
     tool_details.append(dict(assistant_id=m['id'],tools=[n['tool_name'] for n in batch],start=m['timestamp'],stop=max(n['timestamp'] for n in batch),span_s=span))
     if any(re.search('shopping|todoist',n['tool_name'] or '') for n in batch):shspans.append(span)
  if task=='apply':
   task='add' if ops.get('add') else 'update' if ops.get('update') else 'apply_other'
  elif sid in ('api-55239cfe5586f571','api-d2260d45fde0c4b5'):
   task='add_request_snapshot_no_apply'
  elif not shop:task='add_request_no_tool'
  else:task='list_read'
  models=sorted(set(x['model'] for x in ls))
  backend='Strata' if models and all('Strata' in x for x in models) else ('HyperQwen' if models and all('27B' in x for x in models) and start>1794180162.688 else 'unresolved')
  out=dict(session_id=sid,user_id=u['id'],final_id=f['id'],utc=datetime.datetime.fromtimestamp(start,datetime.timezone.utc).isoformat(),
   source=s,task=task,operations=json.dumps(ops,sort_keys=True),backend=backend,model=';'.join(models),
   e2e_s=stop-start,tool_rounds=len(spans),tool_results=len(ts),shopping_results=len(shop),
   tool_span_s=sum(spans),shopping_span_s=sum(shspans),tool_spans=json.dumps(tool_details,separators=(',',':')),llm_calls=len(ls),llm_wait_s=sum(x['stop']-x['start'] for x in ls),
   input_min=min([x['prompt_tokens'] for x in ls],default=0),input_max=max([x['prompt_tokens'] for x in ls],default=0),
   input_sum=sum(x['prompt_tokens'] for x in ls),output_sum=sum(x['completion_tokens'] for x in ls),
   reasoning_present=any(bool(m['reasoning'] or m['reasoning_content']) for m in g),
   voice_marker=any(bool(re.search('audio|voice|transcri',m['content'] or '',re.I)) for m in users),
   user_chars=sum(len(m['content'] or '') for m in users),final_chars=len(f['content'] or ''),
   retries=';'.join(str(x['retries']) for x in ls),statuses=';'.join(str(x['status']) for x in ls),
   request_ids=';'.join(x['request_id'] for x in ls),
   llm_spans=json.dumps([{k:x[k] for k in ('request_id','start','stop','first','prompt_tokens','completion_tokens','retries','fallbacks')} for x in ls],separators=(',',':')),
   message_ids=';'.join(str(m['id']) for m in g),
   requested_add_hint=any(bool(re.search('hinzu|setze|setz|pack|füge',m['content'] or '',re.I)) for m in users))
  print(json.dumps(out))
d.rollback();d.close()
'''
def summary(rows):
    for key in sorted(set((r['backend'],r['source'],r['task']) for r in rows)):
        rs=[r for r in rows if (r['backend'],r['source'],r['task'])==key]
        xs=[float(r['e2e_s']) for r in rs]
        print(key,'N=',len(xs),'range=',[round(min(xs),3),round(max(xs),3)],
              'median=',round(statistics.median(xs),3) if len(xs)>=3 else 'suppressed N<3',
              'p90=',round(sorted(xs)[__import__('math').ceil(.9*len(xs))-1],3) if len(xs)>=10 else 'suppressed N<10')
if '--collect' in sys.argv:
    p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','sudo -n python3 -'],input=REMOTE,text=True,capture_output=True,check=True)
    rows=[json.loads(x) for x in p.stdout.splitlines()]
    assert rows and all(r['e2e_s']>=0 and r['tool_span_s']<=r['e2e_s'] for r in rows)
    with (ROOT/'observations.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(sorted(rows,key=lambda r:r['utc']))
else:
    with (ROOT/'observations.csv').open() as f: rows=list(csv.DictReader(f))
assert len(rows)==10
assert len({r['session_id'] for r in rows})==10
assert abs(statistics.median([float(r['e2e_s']) for r in rows if r['backend']=='HyperQwen' and r['task']=='add'])-26.3549836874)<1e-6
summary(rows)
