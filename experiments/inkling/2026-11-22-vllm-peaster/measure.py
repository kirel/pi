import concurrent.futures as cf
import json, math, time, urllib.request as u, subprocess
from pathlib import Path

out=Path('out')
model='inkling-2-mini'
url='http://127.0.0.1:18826'
swap='http://127.0.0.1:9292'
def post(base,path,data,kind='application/json'):
    if not isinstance(data,bytes):data=json.dumps(data).encode()
    return u.urlopen(u.Request(base+path,data=data,headers={'Content-Type':kind}),timeout=360)
def chat(messages,limit,**extra):
    payload=dict(model=model,messages=messages,max_tokens=limit,temperature=0,chat_template_kwargs={'reasoning_effort':'low'})
    with post(url,'/v1/chat/completions',dict(payload,**extra)) as res:return json.load(res)
def msgs(s):return [{'role':'user','content':s}]
def save(label,data):
    (out/(label+'.json')).write_text(json.dumps(data,indent=2))
    print(label,str(data)[:500],flush=True)
def rawbench(i):
    prompt=f'Document {i}. '+('Diese Zeile dokumentiert einen Messwert der Anlage. '*220)+'\nWrite an extended explanation of the measurement.'
    start=time.monotonic();first=None; usage=None
    with post(url,'/v1/completions',dict(model=model,prompt=prompt,max_tokens=128,ignore_eos=True,temperature=0,stream=True,stream_options={'include_usage':True})) as stream:
        for line in stream:
            if line.startswith(b'data: ') and b'[DONE]' not in line:
                j=json.loads(line[6:]);usage=j.get('usage') or usage
                if first is None and j['choices'] and j['choices'][0].get('text'):first=time.monotonic()
    end=time.monotonic();assert usage and first
    return {'prompt':usage['prompt_tokens'],'generated':usage['completion_tokens'],'ttft':first-start,'decode_tps':(usage['completion_tokens']-1)/(end-first)}
def speech():
    with post(swap,'/v1/audio/speech',dict(model='qwen3-tts',input='Heute scheint die Sonne.',voice='de-host',response_format='wav')) as r:wav=r.read()
    assert wav[:4]==b'RIFF' and len(wav)>1000
    return wav
def asr(wav):
    b='inkling-bench-boundary'
    body=b''
    for k,v in [('model','whisper-large-v3-turbo-q8-crispasr'),('language','de')]:
        body+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body+=f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="probe.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()+wav+f'\r\n--{b}--\r\n'.encode()
    with post(swap,'/v1/audio/transcriptions',body,'multipart/form-data; boundary='+b) as r:t=json.load(r)['text']
    assert t.strip();return t
def embedding():
    with post(swap,'/v1/embeddings',dict(model='qwen3-embedding',input='Messwert der Anlage')) as r:v=json.load(r)['data'][0]['embedding']
    assert len(v)>10 and all(math.isfinite(x) for x in v);return len(v)
smoke=chat(msgs('What is 17 times 23? Reply with the number only.'),512)
save('smoke',smoke['choices'][0]['message']['content'])
assert '391' in str(smoke['choices'][0]['message']['content'])
tool=chat(msgs('Read the status for device pump-17. Use the provided tool.'),512,tools=[{'type':'function','function':{'name':'get_status','parameters':{'type':'object','properties':{'device':{'type':'string'}},'required':['device']}}}])
save('tool',tool['choices'][0]['message'].get('tool_calls'))
# Change the initial prompt on each run. Prefix caching is disabled at launch.
save('rates',[rawbench(i) for i in range(3)])
wav=speech()
rows=[f'Anlage {i:05d}: Status normal, Messwert {i%231:03d}.' for i in range(7000)]
rows[150]='ANLAGE SONNENTAU: Das Kennwort lautet KUPFER-8743.'
def longmsg(n):return msgs('\n'.join(rows[:n])+'\nNenne nur das Kennwort der Anlage SONNENTAU.')
n=3000
for _ in range(6):
    with post(url,'/tokenize',dict(model=model,messages=longmsg(n),chat_template_kwargs={'reasoning_effort':'low'})) as r:count=json.load(r)['count']
    if 64800<=count<=65100:break
    n=int(n*65000/count)
assert 64800<=count<=65100,(n,count)
with cf.ThreadPoolExecutor(4) as pool:
    start=time.monotonic()
    long=pool.submit(chat,longmsg(n),384)
    time.sleep(1)
    companions=[pool.submit(speech),pool.submit(asr,wav),pool.submit(embedding)]
    audio,transcript,dims=[f.result() for f in companions]
    overlap=not long.done()
    j=long.result()
    save('filled',dict(prompt_tokens=j['usage']['prompt_tokens'],output_tokens=j['usage']['completion_tokens'],answer=j['choices'][0]['message']['content'],elapsed_s=time.monotonic()-start,tts_bytes=len(audio),asr=transcript,embedding_dims=dims,companions_completed_before_llm=overlap))
