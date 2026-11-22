import sys,json,time,urllib.request as u,re,pathlib,statistics
mode=sys.argv[1];swap='http://127.0.0.1:9292'
model={'q':'Qwen3.8-27B-Instruct-AutoRound-vLLM','n':'Inkling-2-Mini','v':'inkling-2-mini'}[mode]
base=swap+'/upstream/'+model if mode!='v' else 'http://127.0.0.1:18826'
def post(path,body):
 r=u.Request(base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
 with u.urlopen(r,timeout=300) as f:return json.load(f)
def chat(messages,**kw):
 return post('/v1/chat/completions',dict(model=model,messages=messages,temperature=0,max_tokens=512,**kw))['choices'][0]['message']
def metrics():
 with u.urlopen(base+'/metrics',timeout=10) as f:lines=f.read().decode().splitlines()
 keys=['request_prefill_time_seconds_sum','request_decode_time_seconds_sum','request_prefill_time_seconds_count','prompt_tokens_cached_total']
 return {k:sum(float(l.split()[-1]) for l in lines if l.startswith('vllm:'+k+'{')) for k in keys}
def raw(i):
 p=f'{41091+i} Document. '+('Diese Zeile dokumentiert einen Messwert der Anlage. '*220)+'\nWrite an extended explanation of the measurement.'
 if mode=='n':
  t=post('/completion',dict(prompt=p,n_predict=128,ignore_eos=True,cache_prompt=False,temperature=0))['timings']
  return dict(pp=t['prompt_per_second'],tg=t['predicted_per_second'],n=t['prompt_n'],generated=t['predicted_n'],cached=t.get('cache_n'))
 a=metrics();j=post('/v1/completions',dict(model=model,prompt=p,max_tokens=128,ignore_eos=True,temperature=0))
 for _ in range(80):
  b=metrics()
  if b['request_prefill_time_seconds_count']>a['request_prefill_time_seconds_count']:break
  time.sleep(.15)
 delta={k:b[k]-a[k] for k in a}
 assert delta['request_prefill_time_seconds_count']==1 and delta['prompt_tokens_cached_total']==0,delta
 n=j['usage']['prompt_tokens'];o=j['usage']['completion_tokens']
 return dict(pp=n/delta['request_prefill_time_seconds_sum'],tg=(o-1)/delta['request_decode_time_seconds_sum'],n=n,generated=o,cached=0)
tools=[{'type':'function','function':{'name':'read_meter','description':'Read the two electricity meter readings for an installation. Returns start_wh and end_wh.','parameters':{'type':'object','properties':{'installation':{'type':'string'}},'required':['installation']}}}]
rows=[]
def save():pathlib.Path('comparison/'+mode+'.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
for i,(device,start,end) in enumerate([('Linde-17',21840,25090),('Birke-43',43721,51161),('Ahorn-29',7850,12710)]):
 m=[{'role':'user','content':f'Lies den Stromzähler für {device} mit read_meter. Berechne den Verbrauch in Wh (Endstand minus Anfangsstand). Antworte nur mit der ganzen Zahl.'}]
 t=time.monotonic();a=chat(m,tools=tools); f=a.get('tool_calls') or [];match=False; answer=a.get('content')
 if len(f)==1:
  call=f[0];fn=call['function']
  match=fn['name']=='read_meter' and json.loads(fn['arguments'])=={'installation':device}
  if match:
   m.extend([a,{'role':'tool','tool_call_id':call['id'],'name':'read_meter','content':json.dumps({'start_wh':start,'end_wh':end})}])
   answer=chat(m,tools=tools).get('content')
 rows.append(dict(task=device,expected=end-start,tool_ok=match,answer=answer,seconds=time.monotonic()-t,correct=match and str(answer).strip()==str(end-start)));save()
for i in range(3):
 try:r=raw(i)
 except Exception as e:r={'error':str(e)}
 rows.append(r);save()
print(mode,rows,flush=True)
