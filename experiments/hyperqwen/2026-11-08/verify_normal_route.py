"""Execute inside hermes-local: normal provider credentials are consumed locally, no tools supplied."""
import json,os,pathlib,urllib.request,time
from ruamel.yaml import YAML
try:
 cfg=YAML(typ='safe').load(pathlib.Path('/opt/data/config.yaml').read_text());provider=cfg['providers']['kirelabs-litellm'];key=os.environ[provider['key_env']];url=provider['api'].rstrip('/')
 body={'model':'home-hermes','input':'Reply exactly READY.','max_output_tokens':256,'reasoning':{'effort':'low'},'stream':False,'cache':{'no-cache':True,'no-store':True}}
 req=urllib.request.Request(url+'/responses',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=180) as response:d=json.load(response)
 texts=[c.get('text','') for item in d.get('output',[]) if item.get('type')=='message' for c in item.get('content',[]) if c.get('type')=='output_text'];answer=''.join(texts)
 result={'passed':'READY' in answer,'model':d.get('model'),'requested_model':'home-hermes','transport':provider.get('transport'),'provider_endpoint':url,'answer':answer,'usage':d.get('usage'),'time':time.time()};print(json.dumps(result));assert result['passed']
except Exception as e:print(json.dumps({'passed':False,'error_class':type(e).__name__}));raise SystemExit(1)
