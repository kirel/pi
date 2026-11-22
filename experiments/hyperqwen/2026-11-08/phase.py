"""Durable phase runner with heartbeat, bounded children, and finally restoration on failure."""
import pathlib,subprocess,sys,threading,time,urllib.request,json,os
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108');phase=sys.argv[1];stop=threading.Event()
def heartbeat():
 while not stop.is_set():(R/'heartbeat').touch();stop.wait(10)
threading.Thread(target=heartbeat,daemon=True).start()
def run(*args,timeout=7200):subprocess.run([sys.executable,*map(str,args)],check=True,timeout=timeout)
def wait_pid(pid):
 while pathlib.Path('/proc/'+pid).exists():time.sleep(5)
try:
 (R/'STATE').write_text('RUNNING_'+phase+'\n')
 if phase=='baseline-agents':
  wait_pid('3309748');run(R/'smoke.py','http://172.24.0.2:5801','baseline');run(R/'run_agents.py','baseline')
 elif phase=='baseline-native-retry':
  wait_pid('3347928');run(R/'smoke.py','http://172.24.0.2:5801','baseline');run(R/'run_agents.py','baseline')
 elif phase=='baseline-production-main':
  wait_pid('3329649');run(R/'bench.py','--root',R,'--url','http://172.24.0.2:5801','--arm','baseline-production-main','--lengths','4096,16384,32768','--sampling','production')
 elif phase in ['fast','long','huge']:
  if not (R/'restore-needed').exists():run(R/'candidate.py','unload')
  run(R/'candidate.py',phase)
  started=time.monotonic()
  while True:
   try:
    with urllib.request.urlopen('http://127.0.0.1:18020/health',timeout=3) as r:
     if r.status==200:break
   except Exception:pass
   state=json.loads(subprocess.check_output(['docker','inspect','hyperqwen-bench-candidate']))[0]
   if not state['State']['Running']:raise RuntimeError('candidate_exited_before_ready')
   if time.monotonic()-started>1500:raise TimeoutError('candidate_startup')
   time.sleep(5)
  # Preserve the neighboring GPU services and transient reserve.
  rows=subprocess.check_output(['nvidia-smi','--query-gpu=index,memory.used','--format=csv,noheader,nounits'],text=True)
  assert all(float(l.split(',')[1])<23000 for l in rows.splitlines()[:2]),'Insufficient GPU transient headroom'
  (R/('candidate-'+phase+'-inspect.private.json')).write_bytes(subprocess.check_output(['docker','inspect','hyperqwen-bench-candidate']))
  run(R/'bench.py','--root',R,'--url','http://127.0.0.1:18020','--arm','candidate-'+phase,'--lengths',('4096,16384,32768' if phase=='fast' else ('65536,131072,245760' if phase=='long' else '245760')),'--sampling',('production' if phase=='fast' else 'greedy'))
  if phase=='fast':
   run(R/'smoke.py','http://127.0.0.1:18020','candidate-fast')
   subprocess.run(['docker','exec','litellm-proxy-container','python','/tmp/hyperqwen-routes.py','retarget','candidate'],check=True)
   run(R/'run_agents.py','candidate','source,edit')
  if phase=='long':
   run(R/'bench.py','--root',R,'--url','http://127.0.0.1:18020','--arm','candidate-long-production-main','--lengths','16384','--sampling','production')
   subprocess.run(['docker','exec','litellm-proxy-container','python','/tmp/hyperqwen-routes.py','retarget','candidate-bridge'],check=True)
   run(R/'run_agents.py','candidate-long-bridge')
   run(R/'restore.py')
  if phase=='huge':run(R/'restore.py')
 (R/'STATE').write_text('FINISHED_'+phase+'\n');print('PHASE_FINISHED',phase,flush=True)
except BaseException as e:
 (R/(phase+'-phase-error.json')).write_text(json.dumps({'error_class':type(e).__name__,'time':time.time()}));print('PHASE_FAILED',phase,type(e).__name__,flush=True)
 if (R/'restore-needed').exists() or (R/'cleanup-needed').exists():
  try:run(R/'restore.py',timeout=1800)
  except Exception as re:print('RESTORE_FAILED',type(re).__name__,flush=True)
 raise SystemExit(1)
finally:stop.set()
