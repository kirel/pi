#!/usr/bin/env python3
"""Streamed chat matrix; private fixed corpus, Prometheus deltas, GPU telemetry."""
import argparse,concurrent.futures,hashlib,json,pathlib,random,statistics,subprocess,threading,time,urllib.request,urllib.error
P=argparse.ArgumentParser();P.add_argument('--root',required=True);P.add_argument('--url',required=True);P.add_argument('--arm',required=True);P.add_argument('--lengths',default='4096,16384,32768,65536,131072,245760');P.add_argument('--prepare',action='store_true');P.add_argument('--sampling',choices=['greedy','production'],default='greedy');A=P.parse_args();R=pathlib.Path(A.root);R.mkdir(exist_ok=True);MODEL='Qwen3.8-27B-Instruct-AutoRound-vLLM'
TOOLS=[{'type':'function','function':{'name':'read_source','description':'Read a local source file, without changes.','parameters':{'type':'object','properties':{'path':{'type':'string'}},'required':['path'],'additionalProperties':False}}}]
def call(path,obj=None,timeout=900):
 req=urllib.request.Request(A.url+path,data=None if obj is None else json.dumps(obj).encode(),headers={'Content-Type':'application/json'})
 return urllib.request.urlopen(req,timeout=timeout)
def jcall(path,obj):
 with call(path,obj) as r:return json.load(r)
def hashed(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def messages(text,turn=False):
 m=[{'role':'system','content':'You are a precise local coding assistant. Treat the supplied ledger as data. Answer only from it; do not call tools for this task.'},{'role':'user','content':text}]
 if turn:m += [{'role':'assistant','content':'I have read the ledger.'},{'role':'user','content':'Follow-up: explain the final record and its checksum, then describe the ledger format in detail.'}]
 return m
def tokenize(m):return jcall('/tokenize',{'model':MODEL,'messages':m,'tools':TOOLS,'chat_template_kwargs':{'enable_thinking':False}})['count']
if A.prepare:
 rng=random.Random(20261108);text='\n'.join(f'row {i:06d}: owner=fixture; value={rng.randrange(1000000)}; checksum={rng.getrandbits(64):016x}' for i in range(45000))
 tokens=jcall('/tokenize',{'model':MODEL,'prompt':text})['tokens']
 manifest=[]
 for length in map(int,A.lengths.split(',')):
  for rep in range(3 if length<=65536 else 1):
   prefix=f'Ledger run nonce {length}-{rep}-c37a8.\n';tail='\nFINAL_RECORD: route=amber; checksum=583194. Explain the final record and summarize the format and validation steps in about 250 words.'
   budget=length-tokenize(messages(prefix+tail))
   doc=jcall('/detokenize',{'model':MODEL,'tokens':tokens[:budget]})['prompt']
   m=messages(prefix+doc+tail);n=tokenize(m);f=R/f'corpus-{length}-{rep}.json';f.write_text(json.dumps({'messages':m,'tools':TOOLS,'actual_tokens_nothink':n}));f.chmod(0o600);manifest.append({'file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'target':length,'actual_nothink':n,'rep':rep})
 (R/'corpus-manifest.json').write_text(json.dumps(manifest,indent=2));print('CORPUS_READY',len(manifest),flush=True);raise SystemExit

def metrics():
 with call('/metrics',timeout=15) as r:s=r.read().decode()
 out={}
 for l in s.splitlines():
  if not l or l.startswith('#'):continue
  k=l.split('{')[0].split()[0]
  if any(x in k for x in ['prompt_tokens_total','generation_tokens_total','prefix_cache','request_prefill_time_seconds_sum','request_decode_time_seconds_sum','request_queue_time_seconds_sum','num_requests_running','num_requests_waiting','num_preemptions_total','spec_decode']):
   try:out[k]=out.get(k,0)+float(l.rsplit(' ',1)[1])
   except ValueError:pass
 return out
tele=[];stop=threading.Event()
def monitor():
 while not stop.is_set():
  try:
   rows=subprocess.check_output(['nvidia-smi','--query-gpu=index,memory.used,power.draw,temperature.gpu','--format=csv,noheader,nounits'],text=True)
   tele.append({'time':time.time(),'rows':[[float(x) for x in l.split(',')] for l in rows.splitlines()]})
  except Exception:pass
  stop.wait(2)
threading.Thread(target=monitor,daemon=True).start()
def generate(m,think,seed,budget):
 payload={'model':MODEL,'messages':m,'tools':TOOLS,'tool_choice':'none','max_tokens':budget,'temperature':((1.0 if think else 0.7) if A.sampling=='production' else 0),'top_p':((0.95 if think else 0.8) if A.sampling=='production' else 1),'seed':seed,'stream':True,'stream_options':{'include_usage':True},'chat_template_kwargs':{'enable_thinking':think,'reasoning_effort':'low'},'presence_penalty':(1.5 if A.sampling=='production' else 0),'frequency_penalty':0}
 start=time.monotonic();first=None;last=None;usage={};answer='';reason='';finish=None;chunks=0;first_chunk='';request_metrics=[]
 try:
  with call('/v1/chat/completions',payload) as r:
   for l in r:
    if not l.startswith(b'data: ') or l.strip()==b'data: [DONE]':continue
    e=json.loads(l[6:]);
    if 'error' in e:raise RuntimeError('backend_error')
    if e.get('usage'):usage=e['usage']
    if e.get('metrics'):request_metrics.append(e['metrics'])
    for c in e.get('choices',[]):
     d=c.get('delta',{});s=d.get('content') or '';t=d.get('reasoning_content') or d.get('reasoning') or ''
     if s or t:
      now=time.monotonic();chunks+=1
      if first is None:first=now;first_chunk=s+t
      last=now
     answer+=s;reason+=t
     if c.get('finish_reason'):finish=c['finish_reason']
  end=time.monotonic();nt=usage.get('completion_tokens',0)
  return {'ok':bool(usage) and first is not None,'ttft_s':None if first is None else first-start,'elapsed_s':end-start,'stream_decode_tokens_s':None if first is None or last==first else (nt-1)/(last-first),'stream_tpot_s':None if first is None or nt<2 else (last-first)/(nt-1),'usage':usage,'answer':answer,'reasoning':reason,'reasoning_chars':len(reason),'answer_chars':len(answer),'finish_reason':finish,'truncated':finish=='length','request_metrics':request_metrics,'stream_chunks':chunks,'first_chunk_chars':len(first_chunk),'payload_sha256':hashed(payload),'truth_checksum_present':'583194' in answer}
 except Exception as e:return {'ok':False,'error_class':type(e).__name__,'http_status':getattr(e,'code',None),'elapsed_s':time.monotonic()-start,'payload_sha256':hashed(payload)}
def emit(x):
 with (R/(A.arm+'-raw.jsonl')).open('a') as f:f.write(json.dumps(x)+'\n');f.flush()
 print(json.dumps({k:x.get(k) for k in ['arm','target','rep','think','concurrency','cache','ok']}),flush=True)
# One excluded serving warmup; corpus-prefix warmup uses a separate nonce.
warm=[{'role':'user','content':'Warmup nonce '+A.arm+'. Explain a Python dictionary in 100 words.'}]
emit({'arm':A.arm,'warmup':True,'results':[generate(warm,False,991,128)]})
manifest=json.loads((R/'corpus-manifest.json').read_text());lengths=set(map(int,A.lengths.split(',')))
try:
 for entry in manifest:
  if entry['target'] not in lengths:continue
  data=json.loads((R/entry['file']).read_text());base=data['messages']
  for think in [False,True]:
   for concurrency in ([1,3] if entry['target'] in [16384,32768] else [1]):
    ms=[]
    for i in range(concurrency):
     m=json.loads(json.dumps(base));m[0]['content']=f'Unique request lane {i}; C{concurrency}; think={think}. '+m[0]['content'];ms.append(m)
    for cache in ['cold','reuse','multiturn']:
     if cache=='multiturn':inputs=[m+[{'role':'assistant','content':'I have read the ledger.'},{'role':'user','content':'Follow-up: explain the final checksum and validation process in detail.'}] for m in ms]
     else:inputs=ms
     before=metrics()
     # Concurrent production traffic is never stopped; mark contaminated cells.
     busy=any(v>0 for k,v in before.items() if 'num_requests_running' in k or k.endswith('num_requests_waiting'))
     begin=time.time();ti=len(tele)
     with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:res=list(pool.map(lambda m:generate(m,think,20261108+entry['rep'],256),inputs))
     after=metrics();delta={k:v-before.get(k,0) for k,v in after.items() if '_total' in k or k.endswith('_sum')}
     row={'arm':A.arm,'sampling':A.sampling,'target':entry['target'],'actual_corpus_nothink_tokens':data['actual_tokens_nothink'],'rep':entry['rep'],'think':think,'concurrency':concurrency,'cache':cache,'started_at':begin,'ok':all(r['ok'] for r in res),'busy_before':busy,'results':res,'metrics_delta':delta,'gpu_samples':tele[ti:]};emit(row)
     if not row['ok'] and any(r.get('error_class') in ['TimeoutError','URLError'] for r in res):raise RuntimeError('backend_lost')
finally:
 stop.set();(R/(A.arm+'-telemetry.json')).write_text(json.dumps(tele))
