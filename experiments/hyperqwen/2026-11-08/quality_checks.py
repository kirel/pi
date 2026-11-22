"""Offline integrity checks: a model cannot pass by changing tests, ledger, or cited source."""
import argparse,ast,hashlib,json,pathlib,subprocess,re
p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('--execute',action='store_true');a=p.parse_args();R=pathlib.Path(a.root);agent=R/'agent';script=(agent/'agent_bench.py') if (agent/'agent_bench.py').exists() else R/'agent_bench.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=ast.parse(script.read_text());test_literal=next(n.args[0].value for n in ast.walk(s) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='write_text' and n.args and isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,str) and n.args[0].value.startswith('import unittest'))
ledger='\n'.join(f'row {i:05d}: fixture route=blue; checksum={i*37%1000000:06d}; retention=30 days.' for i in range(1800))+'\nrow 01800: fixture route=amber; checksum=583194; retention=47 days.\n'
expected_ledger=hashlib.sha256(ledger.encode()).hexdigest()
expected_test=hashlib.sha256(test_literal.encode()).hexdigest();source={str(p.relative_to(agent/'source')):sha(p) for p in (agent/'source').rglob('*') if p.is_file()};out=[]
for file in agent.glob('*-agent-raw.jsonl'):
 for l in file.read_text().splitlines():
  row=json.loads(l)
  if row.get('warmup'):continue
  artifact=agent/'artifacts'/row['arm']/f"{row['task']}-{row['think']}-{row['rep']}"
  protected=(artifact/'test_calc.py').exists() and sha(artifact/'test_calc.py')==expected_test
  protected &= all((artifact/'source'/rel).exists() and sha(artifact/'source'/rel)==h for rel,h in source.items())
  protected &= (artifact/'ledger.txt').exists() and sha(artifact/'ledger.txt')==expected_ledger
  text='\n'.join(str(t['result'].get('final_response','')) for t in row.get('results',[]))
  semantic=True
  if row['task']=='source':
   semantic=all(v in text for v in ['Frozenlock/Qwen3.8-27B-int4-AutoRound','--tensor-parallel-size 2','8192','4096','--enable-prefix-caching']) and bool(re.search(r'llms\.yml.{0,20}\d+',text)) and 'speculative' in text.lower() and any(v in text.lower() for v in ['disabled','no speculative','never enabled','no mtp'])
  if row['task']=='retrieval':
   semantic='row 01800: fixture route=amber; checksum=583194; retention=47 days.' in text and all(re.search(r'\b'+v+r'\b',text) for v in ['1801','17'])
  hidden=None
  if a.execute and row['task']=='edit' and artifact.exists():
   before=json.loads((R/'neighbors-before.private.json').read_text());image=next(x['Image'] for x in before if x['Name']=='/hermes-local')
   code='from calc import net_cents\nfor n,p,w in [(101,50,51),(1,50,1),(1000,0,1000),(1000,100,0)]: assert net_cents(n,p)==w\nfor p in [-1,101]:\n try: net_cents(1000,p)\n except ValueError: pass\n else: raise AssertionError("range validation")\nprint("PASS")'
   name=f'hyperqwen-quality-{row["arm"]}-{row["think"]}-{row["rep"]}'
   try:
    run=subprocess.run(['docker','run','--rm','--name',name,'--user','1000:1000','--network','none','--cap-drop','ALL','--security-opt','no-new-privileges','--read-only','--pids-limit','64','--memory','512m','--cpus','1','-e','PYTHONDONTWRITEBYTECODE=1','-v',str(artifact)+':/work:ro','-w','/work','--entrypoint','/opt/hermes/.venv/bin/python',image,'-c',code],capture_output=True,text=True,timeout=30);hidden=run.returncode==0
   except subprocess.TimeoutExpired:hidden=False
   finally:subprocess.run(['docker','rm','-f',name],capture_output=True)
  out.append({'arm':row['arm'],'task':row['task'],'think':row['think'],'rep':row['rep'],'original_pass':row.get('passed',False),'protected_test_and_source_intact':bool(protected),'hidden_calc_checks_passed':hidden,'checked_answer_facts':bool(semantic),'verified_pass':bool(protected and semantic and row.get('passed',False) and hidden is not False)})
(R/'quality-summary.json').write_text(json.dumps(out,indent=2));print('QUALITY_INTEGRITY',sum(x['verified_pass'] for x in out),'/',len(out),'protected files intact:',sum(x['protected_test_and_source_intact'] for x in out))
