import json,re,pathlib,statistics
root=pathlib.Path('/data/ninfer-bench-20261121/fixture')
cur=pathlib.Path('/data/peaster-inkling-5246ccd/comparison')
arms={'q':root/'Qwen3.8-27B-Instruct-AutoRound-vLLM-agent-raw.jsonl','n':root/'ninfer-single-auto-agent-raw.jsonl','v':cur/'fixture/peaster-agent-raw.jsonl'}
results={}
for arm,path in arms.items():
 rows=[]
 for r in map(json.loads,path.open()):
  turns=r.get('results',[])
  answers=[str(t['result'].get('final_response','')) for t in turns]
  text='\n'.join(answers)
  if r['task']=='edit':
   detail={'four_tests_ok':r.get('checks',{}).get('test_rc')==0 and 'Ran 4 tests' in r['checks']['test_output'],'answer_51':bool(re.search(r'\b51\b',answers[-1] if answers else ''))}
  else:
   detail={'exact_quote':'row 01800: fixture route=amber; checksum=583194; retention=47 days.' in (answers[-1] if answers else ''),'line_1801':bool(re.search(r'\b1801\b',text)),'difference_17':bool(re.search(r'\b17\b',answers[-1] if answers else ''))}
  rows.append(dict(task=r['task'],rep=r['rep'],seconds=sum(t['elapsed_s'] for t in turns) if len(turns)==2 else r['elapsed_s'],checks=detail,schemas=r.get('schema_errors'),passed=r['passed'] and all(detail.values()),prompt_sha=r.get('prompt_sha256')))
 assert len(rows)==6
 results[arm]=dict(hermes=rows,fresh=json.load((cur/(arm+'.json')).open()))
for k in ('edit','retrieval'):
 assert len({r['prompt_sha'] for v in results.values() for r in v['hermes'] if r['task']==k})==1
(cur/'results.json').write_text(json.dumps(results,indent=2))
for arm,v in results.items():
 print(arm,'e2e',[(k,round(statistics.median(r['seconds'] for r in v['hermes'] if r['task']==k),2)) for k in ('edit','retrieval')],'pass',sum(r['passed'] for r in v['hermes']),'details',[(r['task'],r['rep'],r['checks'],r['schemas']) for r in v['hermes'] if not r['passed']])
