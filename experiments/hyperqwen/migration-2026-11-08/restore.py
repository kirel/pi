"""Independent, idempotent restoration; never touches neighboring containers."""
import pathlib,json,subprocess,urllib.request,time,sys,os,fcntl
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-migration-20261108');N='Qwen3.8-27B-Instruct-AutoRound-vLLM'
def request(path,data=None):
 req=urllib.request.Request('http://127.0.0.1:9292'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=900) as r:return r.read()
def restore():
 lock=(R/'restore.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX)
 (R/'STATE').write_text('RESTORING\n')
 for name in ['hyperqwen-migration-candidate','hyperqwen-agent-candidate','hyperqwen-agent-baseline','hyperqwen-agent-candidate-long-bridge']:
  subprocess.run(['docker','rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 current=subprocess.run(['docker','inspect',N],capture_output=True,text=True)
 if current.returncode==0 and json.loads(current.stdout)[0]['Config'].get('Labels',{}).get('io.kirelabs.hyperqwen-benchmark')=='reservation':
  subprocess.run(['docker','rm','-f',N],check=True,stdout=subprocess.DEVNULL)
  request('/api/models/unload/'+N,{})
 # Trigger the original manager-owned command, rather than recreating production by hand.
 expected=json.loads((R/'production-inspect.private.json').read_text())
 image=json.loads(subprocess.check_output(['docker','image','inspect',expected['Config']['Image']]))[0]
 assert image['Id']==expected['Image'],'Production image tag changed during benchmark; refusing silent drift'
 response=request('/v1/chat/completions',{'model':N,'messages':[{'role':'user','content':'Reply exactly READY.'}],'max_tokens':16,'temperature':0,'chat_template_kwargs':{'enable_thinking':False}})
 result=json.loads(response);live=json.loads(subprocess.check_output(['docker','inspect',N]))[0]
 assert live['Image']==expected['Image'] and live['Config']['Cmd']==expected['Config']['Cmd'],'Restoration mismatch'
 (R/'restore-verification.json').write_text(json.dumps({'time':time.time(),'image_id':live['Image'],'args_match':True,'usage':result.get('usage'),'answer':result['choices'][0]['message'].get('content'),'running':json.loads(request('/running'))['running']},indent=2))
 subprocess.run(['docker','exec','litellm-proxy-container','python','/tmp/hyperqwen-migration-routes.py','delete'],check=True)
 (R/'cleanup-needed').unlink(missing_ok=True)
 (R/'restore-needed').unlink(missing_ok=True);(R/'STATE').write_text('PRODUCTION_RESTORED\n');print('PRODUCTION_RESTORED',flush=True)
if __name__=='__main__':
 if '--watchdog' in sys.argv:
  while not (R/'watchdog-stop').exists():
   if (R/'restore-needed').exists() or (R/'cleanup-needed').exists():
    age=time.time()-(R/'heartbeat').stat().st_mtime if (R/'heartbeat').exists() else 9999
    if age>600:
     try:restore()
     except Exception as e:
      with (R/'restore-errors.log').open('a') as f:f.write(type(e).__name__+'\n')
   time.sleep(15)
 else:restore()
