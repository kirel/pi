import inspect, json, os, subprocess, sys, time, urllib.request
from pathlib import Path
repo=Path('/home/daniel/code/pi')
sys.path.insert(0,str(repo/'scripts'))
import benchmark_local_model as b

model='Mistral5-Nano-MXFP4-llamaCPP'
base=b.LLAMASWAP+'/v1'
upstream=b.LLAMASWAP+'/upstream/'+model
d=Path.cwd()
for _ in range(120):
    with urllib.request.urlopen(b.LLAMASWAP+'/api/events',timeout=5) as f:
        event=next(e for l in f if l.startswith(b'data:') and (e:=json.loads(l[5:]))['type']=='inflight')
        if json.loads(event['data'])=={'operation':'snapshot'}:
            break
    time.sleep(2)
else:
    raise RuntimeError('busy')
b.load_model(model)
assert {model,'qwen3-embedding','qwen3-tts','whisper-large-v3-turbo-q8-crispasr'} <= {r['model'] for r in b.running_models() if r['state']=='ready'}
extra={'reasoning_effort':'low','reasoning_budget_tokens':128,'top_k':20,'top_p':0.95}
for suite, script in [('ha','benchmark_ha_assist.py'),('shopping','benchmark_shopping_sort.py')]:
    body=dict(extra)
    if suite=='shopping':
        body['temperature']=1.
    with (d/f'{suite}.log').open('w') as log:
        command=[sys.executable,str(repo/'scripts'/script),'--model',model,'--base-url',base,'--extra-body',json.dumps(body),'--allow-cache','--out',str(d/suite)]
        subprocess.run(command,env={**os.environ,'LITELLM_API_KEY':'fixture'},stdout=log,stderr=log,cwd=repo,check=True)
    print(suite,'complete',flush=True)
cases=[]
for length in (4096,8192,14500):
    for rep in range(3):
        seed=2000+length+rep
        text,n=b.build_exact_text(upstream,model,length,seed)
        cases.append(dict(length=length,ref_tokens=n,text=text,seed=seed,rep=rep))
text,n=b.build_exact_text(upstream,model,14500,9064,needle='ANLAGE SONNENTAU: Das Kennwort lautet KUPFER-8743.',needle_frac=.35)
corpus=dict(speed_cases=cases,needle_64k=dict(text=text,ref_tokens=n,needle='KUPFER-8743',target='SONNENTAU'))
(d/'corpus.json').write_text(json.dumps(corpus))
# Same benchmark functions with a context grid that fits the candidate and a bounded reasoning budget.
speed=inspect.getsource(b.run_speed_stage).split('    # Tier 3: 120K')[0]
speed=speed.replace('(4096, 16384, 65536)','(4096, 8192, 14500)').replace('65536','14500').replace('16384','14500').replace('64000','14500')
stream=inspect.getsource(b.stream_chat).replace('"reasoning_effort": reasoning_effort,','"reasoning_effort": reasoning_effort,\n        "reasoning_budget_tokens": 128,')
exec(stream+'\n'+speed,b.__dict__)
b.run_speed_stage('mxfp4',dict(llamaswap_model=model,ctk_low={},ctk_none={}),corpus,d)
