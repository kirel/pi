import json, re, pathlib, sys, math, hashlib, statistics as st
root=pathlib.Path(sys.argv[1])
gold=json.loads((root/'hard/gold.json').read_text())
def load(p):return json.loads(p.read_text())
def sched(case,answer,optimal):
 if not isinstance(answer,dict) or set(answer)!= {'starts','makespan'} or answer['makespan']!=optimal:return False
 starts=answer['starts']
 if not isinstance(starts,dict) or set(starts)!=set(case) or any(type(t)!=int or t<0 for t in starts.values()):return False
 ends={j:starts[j]+v['duration'] for j,v in case.items()}
 if max(ends.values())!=optimal:return False
 for j,v in case.items():
  a,b=starts[j],ends[j]
  if any(ends[k]>a for k in v['after']) or (v['resource']=='A' and a<8 and b>3):return False
  if any(k!=j and w['resource']==v['resource'] and starts[k]<b and ends[k]>a for k,w in case.items()):return False
 return True
def score(arm,group,r):
 k=r['task'];rep=r['rep'];d=root/('hard' if group=='hard' else '')/arm
 turns=r.get('results',r.get('partial_results',[])); answers=[str(t['result'].get('final_response','') or '') for t in turns]
 elapsed=sum(t['elapsed_s'] for t in turns) if len(turns)==2 else r['elapsed_s']
 checks={'completed':len(turns)==2 and all(not any(t['result'].get(v) for v in ('error','failed')) and t['result'].get('completed') is not False for t in turns),'tools':r.get('valid_tool_arguments') is True and r.get('tool_calls',0)>0}
 art=d/'artifacts'/arm/f'{k}-True-{rep}'
 semantic={}
 if k=='edit':
  checks.update(four_tests=r.get('checks',{}).get('test_rc')==0 and 'Ran 4 tests' in r.get('checks',{}).get('test_output',''),original_tests=(art/'test_calc.py').is_file() and hashlib.sha256((art/'test_calc.py').read_bytes()).hexdigest()=='8ff0777b4e84bced3d8f85a52608b350b201a89238441b37bf2504fa05a24b64',rounding_answer=bool(answers and re.search(r'\b51\b',answers[-1])))
 elif k=='retrieval':
  checks.update(quote=bool(answers and 'row 01800: fixture route=amber; checksum=583194; retention=47 days.' in answers[-1]),line=bool(re.search(r'\b1801\b',' '.join(answers))),difference=bool(answers and re.search(r'\b17\b',answers[-1])))
 else:
  case=f'{k}-{rep}';expect=gold[case]
  for i in range(2):
   try:a=json.loads(answers[i])
   except (ValueError,IndexError):a=None
   parser=json.JSONDecoder()
   candidates=[]
   if i<len(answers):
    for match in re.finditer(r'\{',answers[i]):
     try:candidates.append(parser.raw_decode(answers[i][match.start():])[0])
     except ValueError:pass
   semantic[str(i+1)]=any(sched(load(root/'hard/files'/case/'jobs.json'),v,expect[1]['makespan']) if k=='schedule' and i==1 else v==expect[i] for v in candidates)
   checks['answer'+str(i+1)]=sched(load(root/'hard/files'/case/'jobs.json'),a,expect[1]['makespan']) if k=='schedule' and i==1 else a==expect[i]
 return dict(arm=arm,task=k,seed=20261122+rep,seconds=elapsed,pass_all=all(checks.values()),semantic_with_tools=(all(semantic.values()) and checks['tools'] and checks['completed']) if semantic else all(checks.values()),checks=checks,schema_errors=r.get('schema_errors'),error=r.get('error_class'),tool_calls=r.get('tool_calls'))
def summarize(rows):
 out={}
 for k in sorted({r['task'] for r in rows}):
  out[k]={}
  for arm in 'qnv':
   group=[r for r in rows if r['task']==k and r['arm']==arm]
   if not group:continue
   times=[r['seconds'] for r in group]; qs=st.quantiles(times,method='inclusive') if len(times)>1 else times*3
   good=[r['seconds'] for r in group if r['pass_all']]
   out[k][arm]={'n':len(times),'correct':len(good),'median':st.median(times),'q1':qs[0],'q3':qs[2],'median_correct':st.median(good) if good else None}
 return out
rows=[]
for arm in 'qnv':
 for group in ('base','hard'):
  p=root/('hard' if group=='hard' else '')/arm/(arm+'-agent-raw.jsonl')
  if p.exists():
   for l in p.open():
    if l.endswith('\n'):rows.append(score(arm,group,json.loads(l)))
summary=summarize(rows)
print(json.dumps(summary))
if len(sys.argv)>2:
 assert len(rows)==180 and len({(r['arm'],r['task'],r['seed']) for r in rows})==180
 quick={}
 for arm in 'qnv':
  v=load(root/(arm+'.json'));assert len(v)==20
  quick[arm]=v
 (root/'results.json').write_text(json.dumps({'tasks':summary,'runs':rows,'short_and_rates':quick},indent=2))
