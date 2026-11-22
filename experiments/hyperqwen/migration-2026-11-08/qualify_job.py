"""Bounded qualification with independent watchdog and unconditional baseline restoration."""
import pathlib,subprocess,threading,time,urllib.request,json,sys
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-migration-20261108');stop=threading.Event()
def pulse():
 while not stop.is_set():(R/'heartbeat').touch();stop.wait(10)
threading.Thread(target=pulse,daemon=True).start()
def run(name,*args,timeout=1200):subprocess.run([sys.executable,str(R/name),*args],check=True,timeout=timeout)
try:
 (R/'STATE').write_text('QUALIFYING\n');run('candidate.py','unload');run('candidate.py','long')
 end=time.monotonic()+1500
 while True:
  try:
   with urllib.request.urlopen('http://127.0.0.1:18020/health',timeout=3) as p:
    if p.status==200:break
  except Exception:pass
  d=json.loads(subprocess.check_output(['docker','inspect','hyperqwen-migration-candidate']))[0];assert d['State']['Running'],'candidate exited'
  if time.monotonic()>end:raise TimeoutError('candidate startup')
  time.sleep(5)
 subprocess.run(['docker','exec','litellm-proxy-container','python','/tmp/hyperqwen-migration-routes.py','create'],check=True)
 subprocess.run(['docker','exec','litellm-proxy-container','python','/tmp/hyperqwen-migration-routes.py','retarget','candidate-bridge'],check=True)
 end=time.monotonic()+300
 while not (R/'qualification.ready').exists():
  if time.monotonic()>end:raise TimeoutError('qualification harness upload')
  time.sleep(3)
 subprocess.run(['docker','cp',str(R/'qualification.py'),'litellm-proxy-container:/tmp/hyperqwen-qualification.py'],check=True)
 result=subprocess.run(['docker','exec','litellm-proxy-container','python','/tmp/hyperqwen-qualification.py'],capture_output=True,text=True,timeout=900)
 try:d=json.loads(result.stdout.splitlines()[-1])
 except (ValueError,IndexError):d={'passed':False,'error_class':'qualification_output_unavailable'}
 (R/'qualification-results.json').write_text(json.dumps(d,indent=2));assert result.returncode==0 and d['passed'],'qualification did not pass'
 (R/'QUALIFIED').touch();print('QUALIFICATION_PASSED',flush=True)
except BaseException as e:
 (R/'qualification-error.json').write_text(json.dumps({'error_class':type(e).__name__,'time':time.time()}));print('QUALIFICATION_FAILED',type(e).__name__,flush=True)
finally:
 try:run('restore.py',timeout=1800)
 finally:stop.set()
