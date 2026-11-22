"""Read-only production invariants, normal provider proof, and bounded resident-service smoke."""
import pathlib,json,subprocess,time,urllib.request,io,wave,uuid
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-migration-20261108');N='Qwen3.8-27B-Instruct-AutoRound-vLLM'
def inspect(n):return json.loads(subprocess.check_output(['docker','inspect',n]))[0]
def req(path,body=None,timeout=240,headers=None):
 data=None if body is None else json.dumps(body).encode();r=urllib.request.Request('http://127.0.0.1:9292'+path,data=data,headers=headers or {'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=timeout) as p:return p.read()
old=json.loads((R/'neighbors-before.private.json').read_text());prod=inspect(N);oldprod=json.loads((R/'production-inspect.private.json').read_text());env=dict(x.split('=',1) for x in prod['Config']['Env']);flags={'SPEC':'dflash2','CTX':'long','DFLASH_TOKENS':'7','MAX_LEN':'262136','KV_MEM':'5905580032','PTH_FA':'1','VISION':'1','VISION_OFFLOAD':'0','MAX_SEQS':'3','NCCL_P2P_DISABLE':'1'}
checks={'image_matches':prod['Image']=='sha256:e0062715fd48ecee73c9155d9e9c0c5eabce0e257d4dce287b0f22de6023b76d','qualified_tag':prod['Config']['Image']=='kirelabs/hyperqwen:6ab9bd0','gpu_assignment_matches':prod['HostConfig']['DeviceRequests']==oldprod['HostConfig']['DeviceRequests'],'required_flags_match':all(env.get(k)==v for k,v in flags.items())};changes=[];reloads=[]
for before in old:
 name=before['Name'].lstrip('/')
 if name==N:continue
 after=inspect(name)
 if name in ['llamaswap-crispasr-asr','llamaswap-crispasr-tts','litellm-proxy-container']:
  assert before['Image']==after['Image'] and before['HostConfig']['DeviceRequests']==after['HostConfig']['DeviceRequests'],'Reloaded dependency changed image or GPU assignment'
  reloads.append(name);continue
 for k,a,b in [('id',before['Id'],after['Id']),('image',before['Image'],after['Image']),('started',before['State']['StartedAt'],after['State']['StartedAt']),('restarts',before['RestartCount'],after['RestartCount'])]:
  if a!=b:changes.append({'container':name,'field':k})
checks['other_containers_unchanged']=not changes;checks['unexpected_changes']=changes;checks['related_reload_same_images_gpus']=reloads
import yaml
swap=yaml.safe_load(pathlib.Path('/home/daniel/config/llama-swap/config.yaml').read_text());before=yaml.safe_load((R/'config.yaml.before.private').read_text());current={k:v for k,v in swap.items() if k!='models'};original={k:v for k,v in before.items() if k!='models'};checks['manager_other_config_unchanged']=current==original and {k:v for k,v in swap['models'].items() if k!=N}=={k:v for k,v in before['models'].items() if k!=N}
gateway=yaml.safe_load(pathlib.Path('/home/daniel/config/litellm/config.yaml').read_text());previous=yaml.safe_load((R/'litellm.yaml.before.private').read_text());checks['gateway_other_config_unchanged']={k:v for k,v in gateway.items() if k!='model_list'}=={k:v for k,v in previous.items() if k!='model_list'} and [m for m in gateway['model_list'] if m['model_name'] not in [N,N+'-nothink']]==[m for m in previous['model_list'] if m['model_name'] not in [N,N+'-nothink']]
checks['bridge_and_context_persisted']=all(m['litellm_params'].get('use_chat_completions_api') is True and m['model_info']['max_input_tokens']==262136 for m in gateway['model_list'] if m['model_name'] in [N,N+'-nothink'])
# Actual normal Hermes provider path, using its existing key entirely inside the container.
normal=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108/verify_normal_route.py').read_text();p=subprocess.run(['docker','exec','-i','hermes-local','/opt/hermes/.venv/bin/python','-'],input=normal,text=True,capture_output=True,timeout=240);result=json.loads(p.stdout.splitlines()[-1]);checks['normal_hermes_provider_passed']=p.returncode==0 and result['passed'];(R/'normal-provider-result.json').write_text(json.dumps(result,indent=2))
for name in [N,'qwen3-tts','whisper-large-v3-turbo-q8-crispasr']:checks[name+'_health']=json.loads(req('/upstream/'+name+'/health')) if name!=N else {'http_health':'ready'}
e=json.loads(req('/v1/embeddings',{'model':'qwen3-embedding','input':'HyperQwen production verification'}));checks['embedding_dimensions']=len(e['data'][0]['embedding'])
# Generate only a local buffer, never play or send audio to a device.
audio=req('/v1/audio/speech',{'model':'qwen3-tts','voice':'de-host','input':'Bereit.','response_format':'wav'},timeout=300);checks['tts_audio_bytes']=len(audio);assert len(audio)>100
buf=io.BytesIO()
with wave.open(buf,'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000);f.writeframes(b'\0\0'*16000)
boundary='hqmigration'+uuid.uuid4().hex;body=(f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\nwhisper-large-v3-turbo-q8-crispasr\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="silence.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode()+buf.getvalue()+f'\r\n--{boundary}--\r\n'.encode();r=urllib.request.Request('http://127.0.0.1:9292/v1/audio/transcriptions',data=body,headers={'Content-Type':'multipart/form-data; boundary='+boundary})
with urllib.request.urlopen(r,timeout=180) as p:d=json.load(p)
checks['asr_json_returned']='text' in d;checks['gpus']=subprocess.check_output(['nvidia-smi','--query-gpu=index,name,memory.used,power.limit','--format=csv,noheader'],text=True).splitlines();checks['time']=time.time();(R/'production-verification.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2))
assert all(checks[k] for k in ['image_matches','qualified_tag','gpu_assignment_matches','required_flags_match','other_containers_unchanged','manager_other_config_unchanged','gateway_other_config_unchanged','bridge_and_context_persisted','normal_hermes_provider_passed','asr_json_returned']);assert checks['embedding_dimensions']==1024
