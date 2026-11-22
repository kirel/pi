"""Read-only invariants after restoring Qwen. Does not print credentials or full inspect."""
import pathlib,json,subprocess,urllib.request,hashlib,time
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108');old=json.loads((R/'neighbors-before.private.json').read_text());live=json.loads(subprocess.check_output(['docker','inspect',*[x['Id'] for x in old if x['Name']!='/Qwen3.8-27B-Instruct-AutoRound-vLLM']]))
changes=[]
for before,after in zip([x for x in old if x['Name']!='/Qwen3.8-27B-Instruct-AutoRound-vLLM'],live):
 for k,a,b in [('id',before['Id'],after['Id']),('image',before['Image'],after['Image']),('started',before['State']['StartedAt'],after['State']['StartedAt']),('restarts',before['RestartCount'],after['RestartCount'])]:
  if a!=b:changes.append({'container':before['Name'],'field':k})
expected=json.loads((R/'production-inspect.private.json').read_text());current=json.loads(subprocess.check_output(['docker','inspect','Qwen3.8-27B-Instruct-AutoRound-vLLM']))[0]
checks={'image_matches':current['Image']==expected['Image'],'args_match':current['Config']['Cmd']==expected['Config']['Cmd'],'environment_matches':sorted(current['Config'].get('Env',[]))==sorted(expected['Config'].get('Env',[])),'gpu_requests_match':current['HostConfig']['DeviceRequests']==expected['HostConfig']['DeviceRequests'],'neighbors_unchanged':not changes,'neighbor_changes':changes,'neighbor_count':len(live)}
cfg=pathlib.Path('/home/daniel/config/llama-swap/config.yaml');checks['llamaswap_config_byte_identical']=cfg.read_bytes()==(R/'config.yaml.before.private').read_bytes()
ref=pathlib.Path('/home/daniel/config/llama-swap/cache/huggingface/hub/models--Frozenlock--Qwen3.8-27B-int4-AutoRound/refs/main').read_text().strip()
checks['cached_model_revision']=ref;checks['model_revision_matches']=ref=='b4c61732c4f2d8af323d75ba5702b5c7f3361539'
checks['candidate_absent']=subprocess.run(['docker','inspect','hyperqwen-bench-candidate'],capture_output=True).returncode!=0
checks['benchmark_agent_containers_absent']=not subprocess.check_output(['docker','ps','-aq','--filter','name=hyperqwen-agent-'],text=True).strip()
checks['private_routes_removed']=subprocess.run(['docker','exec','litellm-proxy-container','sh','-c','test ! -f /tmp/hyperqwen-benchmark-routes.private.json']).returncode==0
for model in ['Qwen3.8-27B-Instruct-AutoRound-vLLM','qwen3-tts','whisper-large-v3-turbo-q8-crispasr']:
 with urllib.request.urlopen('http://127.0.0.1:9292/upstream/'+model+'/health',timeout=30) as r:checks[model+'_health']=r.status
req=urllib.request.Request('http://127.0.0.1:9292/v1/embeddings',data=json.dumps({'model':'qwen3-embedding','input':'benchmark restoration verification'}).encode(),headers={'Content-Type':'application/json'})
with urllib.request.urlopen(req,timeout=30) as response:d=json.load(response)
checks['embedding_dimensions']=len(d['data'][0]['embedding'])
def prompt_counter():
 with urllib.request.urlopen('http://172.24.0.2:5801/metrics',timeout=10) as response:lines=response.read().decode().splitlines()
 return sum(float(l.rsplit(' ',1)[1]) for l in lines if l.startswith('vllm:prompt_tokens_total{'))
metric_before=prompt_counter()
normal=subprocess.run(['docker','exec','-i','hermes-local','/opt/hermes/.venv/bin/python','-'],input=(R/'verify_normal_route.py').read_text(),text=True,capture_output=True,timeout=240)
try:normal_result=json.loads(normal.stdout.splitlines()[-1])
except (ValueError,IndexError):normal_result={'passed':False,'error_class':'normal_route_output_unavailable'}
(R/'normal-route-verification.json').write_text(json.dumps(normal_result,indent=2));checks['normal_route_passed']=normal.returncode==0 and normal_result.get('passed',False);checks['normal_route_backend_prompt_tokens_delta']=prompt_counter()-metric_before
checks['gpus']=subprocess.check_output(['nvidia-smi','--query-gpu=index,name,memory.used,power.limit','--format=csv,noheader'],text=True).splitlines();checks['time']=time.time()
(R/'final-verification.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2))
assert all(checks[k] for k in ['image_matches','args_match','environment_matches','benchmark_agent_containers_absent','gpu_requests_match','neighbors_unchanged','llamaswap_config_byte_identical','candidate_absent','private_routes_removed','model_revision_matches','normal_route_passed'])
assert checks['normal_route_backend_prompt_tokens_delta']>0,'Normal route did not reach the restored backend'
