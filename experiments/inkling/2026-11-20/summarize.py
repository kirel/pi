import json,pathlib,statistics
R=pathlib.Path(__file__).parent
arms=['qwen','inkling','inkling-tuned','inkling-single','inkling-q8','inkling-q4xl']
out=[]
for arm in arms:
 rows=[json.loads(s) for s in (R/(arm+'-agent-raw.jsonl')).read_text().splitlines()]
 if arm=='inkling-q4xl':
  rows=[r for r in rows if r['task']=='edit']+[json.loads(s) for s in (R/'inkling-q4xl-retrieval-clean-agent-raw.jsonl').read_text().splitlines()]
 assert len(rows)==6 and all(r['valid_tool_arguments'] for r in rows)
 result={'arm':arm,'passed':sum(r['passed'] for r in rows),'total':len(rows),'tool_calls':sum(r['tool_calls'] for r in rows),'tasks':{}}
 for task in ['edit','retrieval']:
  ts=[r['elapsed_s'] for r in rows if r['task']==task];assert len(ts)==3
  result['tasks'][task]={'median_s':round(statistics.median(ts),2),'range_s':[round(min(ts),2),round(max(ts),2)],'trials_s':[round(t,2) for t in ts]}
 out.append(result)
(R/'summary.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
