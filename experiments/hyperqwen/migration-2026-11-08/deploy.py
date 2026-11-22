"""Keep the independent rollback alive while Ansible deploys; restore on any failure."""
import subprocess,pathlib,threading,time,sys
R=pathlib.Path(__file__).resolve().parent;stop=threading.Event();host='daniel@192.168.50.10';remote='/home/daniel/benchmarks/hyperqwen-migration-20261108'
def pulse():
 while not stop.is_set():
  try:subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=5',host,'touch',remote+'/heartbeat'],capture_output=True,timeout=10)
  except subprocess.TimeoutExpired:pass
  stop.wait(20)
threading.Thread(target=pulse,daemon=True).start()
try:
 with (R/'ansible-apply.log').open('w') as out:
  result=subprocess.run(['.venv/bin/ansible-playbook','llm-hyperqwen.yml','--limit','ailab-ubuntu'],stdout=out,stderr=subprocess.STDOUT,timeout=1800)
 if result.returncode:raise RuntimeError('ansible deployment failed')
 print('ANSIBLE_APPLY_SUCCEEDED',flush=True)
except BaseException as e:
 print('APPLY_FAILED',type(e).__name__,flush=True)
 subprocess.run(['ssh','-o','BatchMode=yes',host,'sudo','-n','python3',remote+'/rollback.py'],timeout=1500)
 sys.exit(1)
finally:stop.set()
