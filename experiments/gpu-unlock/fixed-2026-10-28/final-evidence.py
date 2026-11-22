import importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('m','experiments/strata/benchmark_cache_01401.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
code='''import hashlib,json,subprocess
from pathlib import Path
name="Qwen3.8-Flash-Next-IQ3_XXS-Strata"
i=json.loads(subprocess.check_output(["docker","inspect",name]))[0]
c=Path("/home/daniel/config/llama-swap/strata-data/config/strata-iq3_xxs-vision-gpu.json")
r=json.loads(subprocess.check_output(["docker","exec",name,"cat","/tmp/strata-runtime.json"]))
events=subprocess.check_output(["docker","exec",name,"cat","/sys/fs/cgroup/memory.events"],text=True)
print(json.dumps({"image":i["Config"]["Image"],"image_id":i["Image"],"health":i["State"]["Health"]["Status"],"oom_killed":i["State"]["OOMKilled"],"device_requests":i["HostConfig"]["DeviceRequests"],"memory":i["HostConfig"]["Memory"],"memory_swap":i["HostConfig"]["MemorySwap"],"config_sha256":hashlib.sha256(c.read_bytes()).hexdigest(),"runtime":{k:r[k] for k in ("exe","args","gpu","layer_split","vision","lib_dirs")},"memory_events":events}))
'''
m.BASE='http://192.168.50.10:9292/upstream/'+m.MODEL
m.GPU_HOST='daniel@192.168.50.10'
out=Path('experiments/gpu-unlock/fixed-2026-10-28/results/final-checks')
out.mkdir(exist_ok=True)
r=json.loads(m.remote(m.GPU_HOST,['python3','-'],code))
assert r['health']=='healthy' and not r['oom_killed']
assert r['config_sha256']=='285538011720f61546c7f0b55fd7821bf7ecbda3ec3b17a7978e0e6ff3468863'
out.joinpath('runtime.json').write_text(json.dumps(r,indent=2))
with m.request('http://192.168.50.10:9292/running') as response: running=json.load(response)
states=[{'model':r['model'],'state':r['state']} for r in running['running']]
assert len(states)==4 and all(r['state']=='ready' for r in states),states
out.joinpath('running.json').write_text(json.dumps(states,indent=2))
print(states)
for p in ('/', '/health'):
 with m.request('https://strata.kirelabs.org'+p) as response: assert response.status==200
print('Dashboard, health, GPU mapping and config SHA verified')
