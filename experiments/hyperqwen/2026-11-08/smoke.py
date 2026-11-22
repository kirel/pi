import json,urllib.request,pathlib,sys,time
url,arm=sys.argv[1:3];R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108');out=[]
for think in [False,True]:
 p={'model':'Qwen3.8-27B-Instruct-AutoRound-vLLM','messages':[{'role':'user','content':'The fixture checksum is 583194 and route is amber. Return these two fields.'}],'max_tokens':1024,'temperature':0,'seed':20261108,'chat_template_kwargs':{'enable_thinking':think,'reasoning_effort':'low'},'response_format':{'type':'json_schema','json_schema':{'name':'fixture','strict':True,'schema':{'type':'object','properties':{'checksum':{'type':'integer'},'route':{'type':'string'}},'required':['checksum','route'],'additionalProperties':False}}}}
 t=time.monotonic()
 try:
  req=urllib.request.Request(url+'/v1/chat/completions',data=json.dumps(p).encode(),headers={'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=180) as r:d=json.load(r)
  m=d['choices'][0]['message'];v=json.loads(m.get('content') or 'null');out.append({'think':think,'passed':v=={'checksum':583194,'route':'amber'},'response':d,'elapsed_s':time.monotonic()-t})
 except Exception as e:out.append({'think':think,'passed':False,'error_class':type(e).__name__,'elapsed_s':time.monotonic()-t})
(R/(arm+'-schema-smoke.json')).write_text(json.dumps(out,indent=2));print('SCHEMA_SMOKE',arm,[x['passed'] for x in out],flush=True)
