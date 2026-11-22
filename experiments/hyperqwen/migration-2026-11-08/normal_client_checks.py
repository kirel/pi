"""Use existing HA credentials locally; only synthetic provider calls, no device execution."""
import subprocess,json,pathlib,urllib.request,base64,time,sys
p=json.loads(subprocess.check_output(['docker','inspect','homeassistant']))[0];root=pathlib.Path(next(m['Source'] for m in p['Mounts'] if m['Destination']=='/config'));entries=json.loads((root/'.storage/core.config_entries').read_text())['data']['entries'];e=next(x for x in entries if x['entry_id']=='01K9GMZRVZXQSQA2Y8RN2TATGK');key=e['data']['api_key'];BASE='https://litellm.kirelabs.org/v1';out=[]
def call(body,stream=False):
 req=urllib.request.Request(BASE+'/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=240) as response:
  if not stream:return json.load(response)
  name='';arguments='';chunks=0;usage={}
  for line in response:
   if not line.startswith(b'data: '):continue
   data=line[6:].strip()
   if data==b'[DONE]':break
   d=json.loads(data);usage=d.get('usage') or usage;chunks+=1
   for c in d.get('choices',[]):
    for t in c.get('delta',{}).get('tool_calls') or []:
     f=t.get('function',{});name+=f.get('name') or '';arguments+=f.get('arguments') or ''
  return {'name':name,'arguments':json.loads(arguments),'usage':usage,'chunks':chunks}
def run(name,fn):
 t=time.monotonic()
 try:d=fn();d.update(name=name,elapsed_s=time.monotonic()-t)
 except Exception as ex:d={'name':name,'passed':False,'error_class':type(ex).__name__,'http_status':getattr(ex,'code',None)}
 out.append(d)
for model in ['home-ha','home-smart']:
 def test(model=model):
  b={'model':model,'messages':[{'role':'user','content':'The fixture temperature is 21.5 Celsius and 2 windows are open. Return JSON with temperature_c and open_windows.'}],'max_tokens':1024,'temperature':0,'cache':{'no-cache':True,'no-store':True},'response_format':{'type':'json_schema','json_schema':{'name':'ha_fixture','strict':True,'schema':{'type':'object','properties':{'temperature_c':{'type':'number'},'open_windows':{'type':'integer'}},'required':['temperature_c','open_windows'],'additionalProperties':False}}}}
  d=call(b);a=json.loads(d['choices'][0]['message']['content']);return {'passed':a=={'temperature_c':21.5,'open_windows':2},'answer':a,'usage':d.get('usage'),'model':d.get('model')}
 run(model+'-schema',test)
for code,left,right in [('583194','red','blue'),('271828','green','orange'),('314159','purple','yellow')]:
 def test(code=code,left=left,right=right):
  uri='data:image/png;base64,'+base64.b64encode((pathlib.Path('/tmp/hqmigrate-vision')/(code+'.png')).read_bytes()).decode();b={'model':'home-vision','messages':[{'role':'user','content':[{'type':'text','text':'Read the six-digit code and identify the colors of the left and right patches. Return JSON with code, left and right as lowercase English color names.'},{'type':'image_url','image_url':{'url':uri}}]}],'max_tokens':512,'temperature':0,'cache':{'no-cache':True,'no-store':True},'response_format':{'type':'json_object'}};d=call(b);a=json.loads(d['choices'][0]['message']['content']);return {'passed':a=={'code':code,'left':left,'right':right},'answer':a,'usage':d.get('usage'),'model':d.get('model')}
 run('home-vision-'+code,test)
def streamtest():
 expected={'name':'Prüflampe','area':'Testlabor','domain':'light'};b={'model':'home-ha','messages':[{'role':'system','content':'Offline fixture only. No tool handler or real device is executed.'},{'role':'user','content':'Plane das Einschalten der Prüflampe im Testlabor mit domain=light.'}],'tools':[{'type':'function','function':{'name':'HassTurnOn','parameters':{'type':'object','properties':{'name':{'type':'string'},'area':{'type':'string'},'domain':{'type':'string','enum':['light']}},'required':['name','area','domain'],'additionalProperties':False},'strict':True}}],'tool_choice':{'type':'function','function':{'name':'HassTurnOn'}},'max_tokens':1024,'temperature':0,'stream':True,'stream_options':{'include_usage':True},'cache':{'no-cache':True,'no-store':True}};r=call(b,True);r['passed']=r['name']=='HassTurnOn' and r['arguments']==expected;return r
run('home-ha-streaming-tool-contract',streamtest)
# Existing preferred HA provider: a new session, simple readiness prompt, no requested tools.
def hermes_frontend():
 d=next(x for x in entries if x['entry_id']=='01KVRPTJ1FPEA837PXKHHD5251')['data'];session='hyperqwen-migration-20261108-verification';body={'model':'hermes-local','messages':[{'role':'system','content':'This is a readiness check. Do not use tools or change anything. Reply exactly MIGRATION_READY.'},{'role':'user','content':'Reply exactly MIGRATION_READY.'}],'stream':False,'max_tokens':256,'temperature':0,'tool_choice':'none'};req=urllib.request.Request(d['base_url'].rstrip('/')+'/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+d['api_key'],'Content-Type':'application/json','X-Hermes-Session-Key':session})
 with urllib.request.urlopen(req,timeout=300) as response:r=json.load(response);sid=response.headers.get('X-Hermes-Session-Id')
 answer=r['choices'][0]['message'].get('content') or '';return {'passed':'MIGRATION_READY' in answer,'answer':answer,'usage':r.get('usage'),'model':r.get('model'),'endpoint':d['base_url'],'isolated_session_key':session,'response_session_id':sid}
run('preferred-ha-hermes-local-frontend',hermes_frontend)
print(json.dumps({'passed':all(x['passed'] for x in out),'checks':out,'configured_direct_entry_endpoint':e['data']['base_url'],'tested_model_gateway':BASE,'live_device_actions_requested':0},ensure_ascii=False))
