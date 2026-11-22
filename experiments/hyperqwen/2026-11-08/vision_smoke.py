"""Deterministic synthetic-image smoke; no personal image or external tool call."""
import base64,json,pathlib,struct,sys,time,urllib.request,zlib
url,arm=sys.argv[1:3];R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108')
def chunk(kind,data):return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data)&0xffffffff)
w=h=96;png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+bytes([255,0,0])*w)*h))+chunk(b'IEND',b'')
p={'model':'Qwen3.8-27B-Instruct-AutoRound-vLLM','messages':[{'role':'user','content':[{'type':'text','text':'What is the main color? Reply with exactly one lowercase English color word.'},{'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(png).decode()}}]}],'max_tokens':64,'temperature':0,'seed':20261108,'chat_template_kwargs':{'enable_thinking':False}}
t=time.monotonic()
try:
 req=urllib.request.Request(url+'/v1/chat/completions',data=json.dumps(p).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=240) as r:d=json.load(r)
 answer=d['choices'][0]['message'].get('content') or '';out={'passed':answer.lower().strip(' .!\n')=='red','answer':answer,'usage':d.get('usage'),'elapsed_s':time.monotonic()-t,'synthetic_image':'96x96 RGB red; no personal data'}
except Exception as e:out={'passed':False,'error_class':type(e).__name__,'http_status':getattr(e,'code',None),'elapsed_s':time.monotonic()-t}
(R/(arm+'-vision-smoke.json')).write_text(json.dumps(out,indent=2));print(json.dumps(out))
