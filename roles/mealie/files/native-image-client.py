import os,sys,pathlib,json,logging,base64,urllib.request,urllib.error,argparse,stat
parser=argparse.ArgumentParser(description='Send a local PNG/JPEG through the authorized native Mealie MCP tool')
parser.add_argument('slug');parser.add_argument('image_file',type=pathlib.Path);args=parser.parse_args()
home=pathlib.Path(os.environ.get('HERMES_HOME',str(pathlib.Path.home()/'.hermes')))
root=pathlib.Path('/opt/hermes') if pathlib.Path('/opt/hermes').exists() else home/'hermes-agent'
logging.disable(logging.CRITICAL);sys.path.insert(0,str(root))
from tools.mcp_tool_discovery import _owner_secret_mapping
from agent.secret_scope import set_secret_scope
set_secret_scope(_owner_secret_mapping(home),profile_home=str(home))
from tools.mcp_tool_config import _load_mcp_config
v=_load_mcp_config()['litellm_local'];h={**v['headers'],'x-mcp-servers':'mealie','Content-Type':'application/json','Accept':'application/json, text/event-stream'}
assert v['url']=='https://litellm.kirelabs.org/mcp/', 'Unexpected MCP origin'
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  raise urllib.error.HTTPError(req.full_url,code,'Redirect rejected',headers,None)
opener=urllib.request.build_opener(NoRedirect())
def call(method,params):
 req=urllib.request.Request(v['url'],data=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(),headers=h)
 with opener.open(req,timeout=90) as r:
  if r.headers.get('mcp-session-id'):h['mcp-session-id']=r.headers['mcp-session-id']
  raw=r.read().decode();return json.loads(raw) if raw.startswith('{') else next(json.loads(l[5:]) for l in raw.splitlines() if l.startswith('data:'))
call('initialize',{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'mealie-image-client','version':'1'}})
d=call('tools/list',{});tools=d.get('result',{}).get('tools',[]);name=next(t['name'] for t in tools if t['name'].endswith('update_recipes_by_slug_image'))
fd=os.open(args.image_file,os.O_RDONLY|os.O_NOFOLLOW)
with os.fdopen(fd,'rb') as f:
 st=os.fstat(f.fileno())
 if not stat.S_ISREG(st.st_mode) or st.st_size>3_000_000:raise ValueError('Expected image file up to 3 MB')
 png=f.read(3_000_000+1)
if png.startswith(b'\x89PNG\r\n\x1a\n'):extension='png'
elif png.startswith(b'\xff\xd8\xff'):extension='jpg'
else:raise ValueError('Expected PNG/JPEG')
d=call('tools/call',{'name':name,'arguments':{'slug':args.slug,'image':base64.b64encode(png).decode(),'extension':extension}})
r=d.get('result',{});print(json.dumps({'native_tool':name,'catalog_count':len(tools),'image_bytes':len(png),'rpc_error':bool(d.get('error')),'tool_error':bool(r.get('isError')),'success_marker':'"uploaded":true' in json.dumps(r).replace(' ','').replace('\\"','"')}))

if d.get('error') or r.get('isError'):
 sys.exit(1)
