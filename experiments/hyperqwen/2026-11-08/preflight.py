"""Run on inference host. Private snapshot; stdout contains aggregates only."""
import pathlib,subprocess,json,urllib.request,hashlib,datetime,os
root=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108');root.mkdir(exist_ok=True);os.chmod(root,0o700)
def save(name,data):
 p=root/name;p.write_text(json.dumps(data,indent=2));p.chmod(0o600)
def dock(*args):return subprocess.check_output(['docker',*args],text=True)
n='Qwen3.8-27B-Instruct-AutoRound-vLLM';d=json.loads(dock('inspect',n))[0]
assert d['State']['Running'] and any(str(x).startswith('Frozenlock/') for x in d['Config']['Cmd']),'Expected production Qwen, not a benchmark reservation'
save('production-inspect.private.json',d)
save('neighbors-before.private.json',json.loads(dock('inspect',*dock('ps','-q').split())))
for f in ['config.yaml','vllm-club3090/run-vllm.sh']:
 p=pathlib.Path('/home/daniel/config/llama-swap')/f
 if p.exists():
  dst=root/(p.name+'.before.private');dst.write_bytes(p.read_bytes());dst.chmod(0o600)
save('production-summary.json',{'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'image':d['Config']['Image'],'image_id':d['Image'],'cmd':d['Config']['Cmd'],'gpu':d['HostConfig']['DeviceRequests'],'mounts':d['Mounts']})
print('Snapshot saved privately; production image',d['Config']['Image'])
print(subprocess.check_output(['nvidia-smi','--query-gpu=index,name,memory.used,memory.total,power.limit','--format=csv,noheader'],text=True))
swap=json.loads(dock('inspect','llama-swap'))[0];ip=next(iter(swap['NetworkSettings']['Networks'].values()))['IPAddress']
metrics=urllib.request.urlopen('http://'+ip+':5801/metrics',timeout=10).read().decode()
for l in metrics.splitlines():
 if not l.startswith('#') and any(x in l.split('{')[0] for x in ['num_requests_running','num_requests_waiting']):print(l)
