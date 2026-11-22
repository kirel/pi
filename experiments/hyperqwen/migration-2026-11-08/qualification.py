"""Real frontend/backend compatibility checks; synthetic images and unexecuted HA tool plans."""
import json,pathlib,urllib.request,time,hashlib,base64,zlib,struct,sys
S=pathlib.Path('/tmp/hyperqwen-migration-routes.private.json');key=json.loads(S.read_text())['key'];BASE='https://litellm.kirelabs.org/v1';results=[]
DIGITS=['11111100011000110001100011000111111','00100011000010000100001000010001110','11111000010000111111100001000011111','11111000010000101111000010000111111','10001100011000111111000010000100001','11111100001000011111000010000111111','11111100001000011111100011000111111','11111000010001000100010000100001000','11111100011000111111100011000111111','11111100011000111111000010000111111']
COLORS={'red':(255,0,0),'blue':(0,0,255),'green':(0,170,0),'orange':(255,140,0),'purple':(150,0,190),'yellow':(255,230,0)}
def png(code,left,right):
 w,h=512,256;b=bytearray([255]*(w*h*3))
 def rect(x,y,ww,hh,c):
  for yy in range(y,y+hh):
   for xx in range(x,x+ww):b[(yy*w+xx)*3:(yy*w+xx)*3+3]=bytes(c)
 for i,d in enumerate(code):
  for k,v in enumerate(DIGITS[int(d)]):
   if v=='1':rect(105+i*48+(k%5)*8,25+(k//5)*8,8,8,(0,0,0))
 rect(65,145,90,75,COLORS[left]);rect(355,145,90,75,COLORS[right])
 def chunk(k,d):return struct.pack('!I',len(d))+k+d+struct.pack('!I',zlib.crc32(k+d)&0xffffffff)
 data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+b[y*w*3:(y+1)*w*3] for y in range(h))))+chunk(b'IEND',b'')
 return data

def call(body,kind='chat'):
 req=urllib.request.Request(BASE+('/chat/completions' if kind=='chat' else '/responses'),data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=180) as response:return json.load(response)
def text(d,kind):
 if kind=='chat':return d['choices'][0]['message'].get('content') or ''
 return ''.join(c.get('text','') for x in d.get('output',[]) if x.get('type')=='message' for c in x.get('content',[]) if c.get('type')=='output_text')
def record(name,fn):
 t=time.monotonic()
 try:d=fn();d.update(name=name,elapsed_s=time.monotonic()-t)
 except Exception as e:d={'name':name,'passed':False,'error_class':type(e).__name__,'http_status':getattr(e,'code',None),'elapsed_s':time.monotonic()-t}
 results.append(d)
vision_schema={'type':'object','properties':{'code':{'type':'string'},'left':{'type':'string'},'right':{'type':'string'}},'required':['code','left','right'],'additionalProperties':False}
for i,(code,left,right) in enumerate([('583194','red','blue'),('271828','green','orange'),('314159','purple','yellow')]):
 image=png(code,left,right);uri='data:image/png;base64,'+base64.b64encode(image).decode();imagehash=hashlib.sha256(image).hexdigest()
 for kind in ['chat','responses']:
  def test(kind=kind,code=code,left=left,right=right,uri=uri,imagehash=imagehash):
   prompt='Read the six-digit number at the top of this image. Identify the color of the LEFT and RIGHT rectangular patches. Return code, left and right; use lowercase English color names.'
   body={'model':'hqmigrate-20261108-nothink','temperature':0,'seed':20261108+i,'stream':False,'cache':{'no-cache':True,'no-store':True}}
   if kind=='chat':body.update(messages=[{'role':'user','content':[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':uri}}]}],max_tokens=512,response_format={'type':'json_schema','json_schema':{'name':'vision_probe','strict':True,'schema':vision_schema}})
   else:body.update(input=[{'role':'user','content':[{'type':'input_text','text':prompt},{'type':'input_image','image_url':uri}]}],max_output_tokens=512,text={'format':{'type':'json_schema','name':'vision_probe','strict':True,'schema':vision_schema}})
   d=call(body,kind);v=json.loads(text(d,kind));return {'passed':v=={'code':code,'left':left,'right':right},'answer':v,'usage':d.get('usage'),'image_sha256':imagehash,'endpoint':kind,'response_model':d.get('model')}
  record('vision-ocr-colors-'+kind+'-'+str(i),test)
for think in [False,True]:
 for rep in range(3):
  def schema_test(think=think,rep=rep):
   schema={'type':'object','properties':{'temperature_c':{'type':'number'},'open_windows':{'type':'integer'}},'required':['temperature_c','open_windows'],'additionalProperties':False}
   body={'model':'hqmigrate-20261108-'+('think' if think else 'nothink'),'messages':[{'role':'user','content':'Read this synthetic Home Assistant fixture: temperature_c=21.5, open_windows=2. Return exactly these fields as JSON. Do not call any tools.'}],'max_tokens':1024,'temperature':1.0,'seed':20261108+rep,'response_format':{'type':'json_schema','json_schema':{'name':'ha_fixture','strict':True,'schema':schema}},'cache':{'no-cache':True,'no-store':True}}
   d=call(body);v=json.loads(text(d,'chat'));return {'passed':v=={'temperature_c':21.5,'open_windows':2},'answer':v,'usage':d.get('usage'),'endpoint':'chat'}
  record('ha-structured-'+str(think)+'-'+str(rep),schema_test)
  def tool_test(think=think,rep=rep):
   params={'type':'object','properties':{'name':{'type':'string'},'area':{'type':'string'},'domain':{'type':'string','enum':['light']}},'required':['name','area','domain'],'additionalProperties':False}
   body={'model':'hqmigrate-20261108-'+('think' if think else 'nothink'),'messages':[{'role':'system','content':'This is an offline Home Assistant-shaped tool contract fixture. Tool calls will NOT be executed on real devices.'},{'role':'user','content':'Schalte die Prüflampe im Testlabor ein. Verwende name=Prüflampe, area=Testlabor und domain=light.'}],'tools':[{'type':'function','function':{'name':'HassTurnOn','description':'Plan an action on a synthetic test light; this fixture never executes devices.','parameters':params,'strict':True}}],'tool_choice':{'type':'function','function':{'name':'HassTurnOn'}},'temperature':1.0,'seed':20261108+rep,'max_tokens':1024,'cache':{'no-cache':True,'no-store':True}}
   d=call(body);tc=d['choices'][0]['message'].get('tool_calls') or [];f=tc[0]['function'] if tc else {};v=json.loads(f.get('arguments','null'));return {'passed':len(tc)==1 and f.get('name')=='HassTurnOn' and v=={'name':'Prüflampe','area':'Testlabor','domain':'light'},'tool_name':f.get('name'),'arguments':v,'usage':d.get('usage'),'tool_execution':'none; fixture contract only'}
  record('ha-tool-contract-'+str(think)+'-'+str(rep),tool_test)
out={'passed':all(x['passed'] for x in results),'checks':results,'time':time.time(),'live_device_actions':0};print(json.dumps(out,ensure_ascii=False));sys.exit(0 if out['passed'] else 1)
