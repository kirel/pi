"""Execute inside existing LiteLLM container. Two private, cache-disabled aliases; no defaults changed."""
import os,json,pathlib,urllib.request,urllib.error,sys
S=pathlib.Path('/tmp/hyperqwen-migration-routes.private.json');ADMIN=os.environ['LITELLM_MASTER_KEY'];BASE='http://127.0.0.1:4000'
def api(path,obj=None):
 req=urllib.request.Request(BASE+path,data=None if obj is None else json.dumps(obj).encode(),headers={'Authorization':'Bearer '+ADMIN,'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)
 except urllib.error.HTTPError as e:
  if e.code==404 and path=='/model/delete':return {}
  raise

def add_models(state,arm):
 state.update(ids=[],aliases=[],arm=arm)
 for think in [False,True]:
  alias='hqmigrate-20261108-'+('think' if think else 'nothink')
  params={'model':'openai/Qwen3.8-27B-Instruct-AutoRound-vLLM','api_base':('http://ailab-ubuntu.lan:9292/v1' if arm=='baseline' else 'http://hyperqwen-migration-candidate:18020/v1'),'api_key':'unused','extra_body':{'chat_template_kwargs':{'enable_thinking':think,'reasoning_effort':'low'}},'temperature':(1.0 if think else 0.7),'top_p':(0.95 if think else 0.8),'presence_penalty':1.5,'use_chat_completions_api':arm.endswith('bridge'),'caching':False,'cache':{'no-cache':True,'no-store':True}}
  response=api('/model/new',{'model_name':alias,'litellm_params':params,'model_info':{'supports_vision':True,'supports_function_calling':True,'supports_reasoning':True,'max_input_tokens':262136,'max_output_tokens':32768}})
  state['ids'].append(response['model_info']['id']);state['aliases'].append(alias);S.write_text(json.dumps(state))
if sys.argv[1]=='create':
 assert not S.exists(),'Benchmark state already exists'
 state={};S.write_text('{}');S.chmod(0o600);add_models(state,'baseline')
 key=api('/key/generate',{'models':state['aliases'],'key_alias':'hyperqwen-migration-20261108','duration':'12h','max_budget':1,'metadata':{'purpose':'temporary isolated local GPU benchmark'},'object_permission':{'mcp_access_groups':[]}})
 state['key']=key['key'];S.write_text(json.dumps(state));S.chmod(0o600);print('PRIVATE_ROUTES_CREATED',len(state['ids']))
elif sys.argv[1]=='retarget':
 state=json.loads(S.read_text())
 for id in state['ids']:api('/model/delete',{'id':id})
 add_models(state,sys.argv[2]);print('PRIVATE_ROUTES_RETARGETED',state['arm'])
elif sys.argv[1]=='delete' and S.exists():
 state=json.loads(S.read_text())
 if state.get('key'):
  api('/key/delete',{'keys':[state['key']]});state.pop('key');S.write_text(json.dumps(state))
 for id in list(state.get('ids',[])):
  api('/model/delete',{'id':id});state['ids'].remove(id);S.write_text(json.dumps(state))
 S.unlink();print('PRIVATE_ROUTES_REMOVED')
