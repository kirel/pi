"""Targeted candidate lifecycle. Execute only under the independent restore watchdog."""
import pathlib,json,subprocess,sys,time,urllib.request
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-migration-20261108');N='Qwen3.8-27B-Instruct-AutoRound-vLLM';C='hyperqwen-migration-candidate';mode=sys.argv[1]
def docker(*args,**kwargs):return subprocess.run(['docker',*args],check=True,**kwargs)
if mode=='unload':
 cfg=pathlib.Path('/home/daniel/config/llama-swap/config.yaml');saved=R/'config.yaml.before.private'
 if saved.exists():assert cfg.read_bytes()==saved.read_bytes(),'LlamaSwap config changed during benchmark; no disruption'
 expected=json.loads((R/'production-inspect.private.json').read_text());live=json.loads(subprocess.check_output(['docker','inspect',N]))[0];assert live['Image']==expected['Image'] and live['Config']['Cmd']==expected['Config']['Cmd']
 assert json.loads(subprocess.check_output(['docker','image','inspect',expected['Config']['Image']]))[0]['Id']==expected['Image'],'Production image tag drift; no stop'
 with urllib.request.urlopen('http://172.24.0.2:5801/metrics',timeout=10) as response:
  for l in response.read().decode().splitlines():
   if l.startswith('vllm:num_requests_running{') or l.startswith('vllm:num_requests_waiting{'):assert float(l.rsplit(' ',1)[1])==0,'Production busy; no stop'
 (R/'heartbeat').touch();(R/'restore-needed').touch();(R/'STATE').write_text('SWITCHING_TO_CANDIDATE\n')
 req=urllib.request.Request('http://127.0.0.1:9292/api/models/unload/'+N,data=b'',method='POST')
 with urllib.request.urlopen(req,timeout=60) as response:assert response.status==200
 deadline=time.monotonic()+30
 while subprocess.run(['docker','inspect',N],capture_output=True).returncode==0:
  if time.monotonic()>deadline:raise TimeoutError('Original Qwen container removal')
  time.sleep(.5)
 (R/'after-unload-gpu.txt').write_text(subprocess.check_output(['nvidia-smi','--query-gpu=index,name,memory.used,power.limit','--format=csv,noheader'],text=True))
 # Reserve only the production Qwen name: an unsolicited request cannot start a second GPU engine.
 docker('create','--name',N,'--label','io.kirelabs.hyperqwen-benchmark=reservation','--entrypoint','sleep',expected['Image'],'7200',stdout=subprocess.DEVNULL)
 print('QWEN_UNLOADED_NAME_RESERVED',flush=True)
else:
 assert (R/'restore-needed').exists(),'No armed restoration'
 subprocess.run(['docker','rm','-f',C],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 expected=json.loads((R/'production-inspect.private.json').read_text());gpus=expected['HostConfig']['DeviceRequests'][0]['DeviceIDs']
 env={'HOME':'/cache','PREPARE':'0','VERIFY':'0','SPEC':'dflash2','CTX':mode,'DFLASH_TOKENS':'7','GPU_UTIL':'0.755','MAX_SEQS':'3','KV_MEM':('5368709120' if mode=='fast' else '5905580032'),'MAX_LEN':('65536' if mode=='fast' else '262136'),'VISION':'1','VISION_OFFLOAD':'0','MODEL':'/model','DRAFT':'/drafter','PTH_FA':('1' if mode=='long' else '0'),'PREFIX_CACHE':'1','NCCL_P2P_DISABLE':'1','NCCL_CUMEM_ENABLE':'0','VLLM_WORKER_MULTIPROC_METHOD':'spawn','OMP_NUM_THREADS':'1','PORT':'18020','HOST':'0.0.0.0','REQ_METRICS':'1','INT8_ACT':'int8','EXTRA_ARGS':'--tensor-parallel-size 2 --disable-custom-all-reduce --served-model-name '+N+' --dtype bfloat16','VLLM_NO_USAGE_STATS':'1'}
 # Listener is container-private, with no published host port.
 cmd=['run','-d','--name',C,'--label','io.kirelabs.hyperqwen-benchmark=candidate','--runtime','nvidia','--gpus','"device='+','.join(gpus)+'"','--network','litellm_llm-network','-p','127.0.0.1:18020:18020','--ipc','host','--memory','24g','--memory-swap','24g','-v',str(R/'cache')+':/cache','-v',str(R/'drafter')+':/drafter:ro','-v','/home/daniel/config/llama-swap/cache/huggingface/hub/models--Frozenlock--Qwen3.8-27B-int4-AutoRound:/hf-model:ro','-v',str(R/'models'/'Qwen3.8-27B-W4A16-AutoRound-fast')+':/model:ro']
 for k,v in env.items():cmd += ['-e',k+'='+v]
 cmd+=['local/hyperqwen-bench-full:6ab9bd0','single']
 (R/('candidate-'+mode+'-launch.json')).write_text(json.dumps({'docker_args':cmd,'upstream_commit':'6ab9bd05cb84b538a6595d634f3e337ac8a80856','checkpoint_manifests':{p.name:json.loads(p.read_text()) for p in [R/'base-model-manifest.json',R/'fast-model-manifest.json',R/'drafter-manifest.json']},'comparison':'stack-vs-stack: compressed-tensors body + requantized lm_head/MTP/embedding, BF16 or int8 KV and FP16 recurrent state'},indent=2))
 docker(*cmd,stdout=subprocess.DEVNULL)
 log=(R/('qualification-'+mode+'-runtime.log')).open('w');subprocess.Popen(['docker','logs','--timestamps','-f',C],stdout=log,stderr=subprocess.STDOUT,start_new_session=True);log.close()
 print('CANDIDATE_LAUNCHED',mode,flush=True)
