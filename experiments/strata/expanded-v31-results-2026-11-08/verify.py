"""Verify restored client paths and preserve evidence without reading secrets."""
import json
import math
from pathlib import Path
import subprocess
import urllib.request
import uuid

import benchmark as b

ROOT=Path(__file__).resolve().parent
assert len((ROOT/'results.jsonl').read_text().splitlines())==1056,'Run must finish first'

def post(path,payload):
    req=urllib.request.Request(b.BASE+path,json.dumps(payload).encode(),{'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=240) as r:return r.read()

answer=json.loads(post('/v1/chat/completions',dict(model=b.MODELS['gsq'],messages=[{'role':'user','content':'Antworte ausschließlich 42.'}],reasoning_effort='none',temperature=0,max_tokens=32)))
assert answer['choices'][0]['message']['content'].strip()=='42'
state=b.call(b.BASE+'/upstream/'+b.MODELS['gsq'],'/v1/status')
assert state['loaded'] and state['engine']=='0.1.58' and state['cache_max_tokens']==131072 and state['activity']['in_flight']==0
with urllib.request.urlopen('https://strata.kirelabs.org/health',timeout=20) as response:
    health=json.load(response)
assert health.get('model')==state['model'] and health.get('loaded') is True and health.get('status')=='ok',health

e=json.loads(post('/v1/embeddings',{'model':'qwen3-embedding','input':'Kurzer Funktionstest.'}))['data'][0]['embedding']
assert len(e)==1024 and all(math.isfinite(x) for x in e)
wav=post('/v1/audio/speech',{'model':'qwen3-tts','voice':'de-host','input':'Das ist ein kurzer Funktionstest.','response_format':'wav'})
assert len(wav)>1000 and wav[:4]==b'RIFF' and wav[8:12]==b'WAVE'
boundary='strata-probe-'+uuid.uuid4().hex
body=(f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\nwhisper-large-v3-turbo-q8-crispasr\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="probe.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode()+wav+f'\r\n--{boundary}--\r\n'.encode()
req=urllib.request.Request(b.BASE+'/v1/audio/transcriptions',body,{'Content-Type':'multipart/form-data; boundary='+boundary})
with urllib.request.urlopen(req,timeout=240) as response:text=json.load(response)['text']
assert 'funktionstest' in text.casefold()

def remote(args):return b.ssh(args,capture_output=True,text=True,check=True).stdout
containers=remote(['docker','ps','--format','{{.Names}} {{.ID}} {{.Image}}'])
(ROOT/'containers-after.txt').write_text(containers)
paths=[line.split(maxsplit=1)[1].strip() for line in (ROOT/'profiles-before.txt').read_text().splitlines()]
profiles=remote(['sha256sum',*paths]);(ROOT/'profiles-after.txt').write_text(profiles)
assert profiles==(ROOT/'profiles-before.txt').read_text(),'Prepared profile changed'
before={line.split()[0]:line.split()[1:] for line in (ROOT/'containers-before.txt').read_text().splitlines()}
after={line.split()[0]:line.split()[1:] for line in containers.splitlines()}
unrelated={name:after.get(name)==value for name,value in before.items() if name not in b.MODELS.values()}
devices=json.loads(remote(['docker','inspect','--format','{{json .HostConfig.DeviceRequests}}',b.MODELS['gsq']]))
assert {u for request in devices for u in request['DeviceIDs']}=={
    'GPU-c6f73144-d84f-a322-c5c0-32f97393fbbc','GPU-7566fbd0-a6b8-d750-7bb1-360da4feee1c'}
image=remote(['docker','inspect','--format','{{.Config.Image}}',b.MODELS['gsq']]).strip()
assert image==b.IMAGE
limits=remote(['docker','inspect','--format','{{.HostConfig.Memory}} {{.HostConfig.MemorySwap}} {{.State.OOMKilled}}',b.MODELS['gsq']]).split()
assert limits==['30064771072','30064771072','false']
final=json.loads(post('/v1/chat/completions',dict(model=b.MODELS['gsq'],messages=[{'role':'user','content':'Antworte ausschließlich 42.'}],reasoning_effort='none',temperature=0,max_tokens=32)))
assert final['choices'][0]['message']['content'].strip()=='42'
result=dict(restored_model=b.MODELS['gsq'],state=state,https_health=health,
    embedding=dict(passed=True,dimensions=len(e)),tts=dict(passed=True,bytes=len(wav)),
    asr=dict(passed=True,text=text),prepared_profiles_unchanged=True,
    unrelated_container_identity_preserved=unrelated,device_requests=devices,
    image=image,memory_limits_and_oom_state=limits,chat_after_companion_requests=True)
(ROOT/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
