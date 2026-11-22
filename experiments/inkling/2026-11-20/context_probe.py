import json,time,urllib.request,pathlib,sys
R=pathlib.Path('/home/daniel/inkling-bench-20261120');N='Inkling-2-Mini-benchmark';base='http://127.0.0.1:9292'
def post(path,p):
 req=urllib.request.Request(base+path,data=json.dumps(p).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=600) as f:return json.load(f)
rows=['row %05d route=blue checksum=%06d retention=30 days.'%(i,i*37%1000000) for i in range(12000)]
lo,hi=1,len(rows)
while lo<hi:
 m=(lo+hi+1)//2
 n=len(post('/upstream/'+N+'/tokenize',{'content':'\n'.join(rows[:m])})['tokens'])
 if n<int(sys.argv[2] if len(sys.argv)>2 else 58000):lo=m
 else:hi=m-1
s='\n'.join(rows[:lo]);s+='\nFINAL_RECORD: route=amber; checksum=583194; retention=47 days.\nAntworte nur mit Route, Pruefsumme und Aufbewahrung des FINAL_RECORD.'
t=time.monotonic();d=post('/v1/chat/completions',{'model':N,'messages':[{'role':'user','content':s}],'temperature':0,'max_tokens':512,'reasoning_effort':'low'})
msg=d['choices'][0]['message'];text=msg.get('content') or '';out={'arm':sys.argv[1],'elapsed_s':time.monotonic()-t,'usage':d.get('usage'),'passed':all(x in text for x in ['amber','583194','47']),'answer':text,'finish_reason':d['choices'][0]['finish_reason']}
(R/(sys.argv[1]+'-context.json')).write_text(json.dumps(out,indent=2));print(json.dumps(out))
