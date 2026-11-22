import json,urllib.request,time
base='http://127.0.0.1:8188'
def call(path,data=None):
 r=urllib.request.Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 return json.load(urllib.request.urlopen(r,timeout=30))
p={
 '1':{'class_type':'UNETLoader','inputs':{'unet_name':'z_image_turbo_nvfp4.safetensors','weight_dtype':'default'}},
 '2':{'class_type':'CLIPLoader','inputs':{'clip_name':'qwen_3_4b.safetensors','type':'lumina2','device':'default'}},
 '3':{'class_type':'VAELoader','inputs':{'vae_name':'ae.safetensors'}},
 '4':{'class_type':'CLIPTextEncode','inputs':{'clip':['2',0],'text':'A red ceramic teapot on a wooden table, daylight, photograph'}},
 '5':{'class_type':'ConditioningZeroOut','inputs':{'conditioning':['4',0]}},
 '6':{'class_type':'EmptySD3LatentImage','inputs':{'width':256,'height':256,'batch_size':1}},
 '7':{'class_type':'KSampler','inputs':{'model':['1',0],'seed':20261110,'steps':8,'cfg':1.0,'sampler_name':'euler','scheduler':'simple','positive':['4',0],'negative':['5',0],'latent_image':['6',0],'denoise':1.0}},
 '8':{'class_type':'VAEDecode','inputs':{'samples':['7',0],'vae':['3',0]}},
 '9':{'class_type':'SaveImage','inputs':{'images':['8',0],'filename_prefix':'update-smoke-20261110-nvfp4'}}}
assert call('/queue')=={'queue_running':[],'queue_pending':[]}
x=call('/prompt',{'prompt':p,'client_id':'media-update-20261110'}); print(json.dumps(x),flush=True)
open('/home/daniel/media-update-20261110/comfy-smoke-submission.json','w').write(json.dumps(x))
if 'prompt_id' not in x: raise SystemExit(1)
for _ in range(180):
 h=call('/history/'+x['prompt_id'])
 if h:
  print(json.dumps(h),flush=True)
  open('/home/daniel/media-update-20261110/comfy-smoke-history.json','w').write(json.dumps(h))
  assert h[x['prompt_id']]['status']['status_str']=='success'; break
 time.sleep(2)
else: raise SystemExit('generation timeout')
