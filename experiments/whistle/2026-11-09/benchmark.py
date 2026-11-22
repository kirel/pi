import os
os.environ['CACTUS_TELEMETRY']='0'
import json,time,wave,io,math,re,statistics,resource,subprocess
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np
from scipy.signal import resample_poly
import cactus
ROOT=Path(__file__).resolve().parent
texts=[
'Schalte bitte das Licht in der Küche ein.',
'Dimme die Lampe im Wohnzimmer auf dreißig Prozent.',
'Schalte das Licht im Schlafzimmer nicht aus.',
'Stelle die Heizung im Badezimmer auf zweiundzwanzig Grad.',
'Wie viel Strom erzeugt die Solaranlage gerade?',
'Erinnere mich morgen um Viertel nach sieben an den Müll.',
'Setze Milch, Äpfel und Vollkornbrot auf die Einkaufsliste.',
'Spiele Musik im Wohnzimmer und stelle die Lautstärke auf zwanzig Prozent.',
'Anna und Daniel treffen Marian und Nele am Samstag in Düsseldorf.',
'Öffne Home Assistant und prüfe den Status von Hermes und LiteLLM.',
'Der Batteriespeicher ist zu achtundsechzig Prozent geladen und das Auto lädt mit elf Kilowatt.',
'Ich komme heute etwas später nach Hause. Bitte lass das Licht im Flur eingeschaltet und schalte die Heizung erst um halb acht herunter.'
]
def post(path,data,ctype='application/json'):
    with urlopen(Request('http://localhost:9292'+path,data=data,headers={'Content-Type':ctype}),timeout=180) as r:return r.read()
def norm(s):return re.sub(r'[^\w\s]','',s.lower()).split()
def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]
assert distance(['a','b'],['a','c'])==1 and distance([],['x'])==1
samples=[]
for i,text in enumerate(texts):
    path=ROOT/f'{i:02}.wav'
    if not path.exists():
        raw=post('/v1/audio/speech',json.dumps({'model':'qwen3-tts','input':text,'voice':'de-host','response_format':'wav'}).encode())
        with wave.open(io.BytesIO(raw)) as w:
            assert w.getsampwidth()==2
            rate=w.getframerate(); a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,w.getnchannels()).mean(axis=1)
        g=math.gcd(rate,16000); a=resample_poly(a,16000//g,rate//g)
        with wave.open(str(path),'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(np.clip(a,-32768,32767).astype('<i2').tobytes())
    with wave.open(str(path)) as w:duration=w.getnframes()/w.getframerate()
    samples.append({'id':i,'reference':text,'duration':duration})
    print('audio',i,round(duration,2),flush=True)
(ROOT/'samples.json').write_text(json.dumps(samples,ensure_ascii=False,indent=2))
start=time.perf_counter(); whistle=cactus.Whistle(); print('load',time.perf_counter()-start,flush=True)
def transcribe(engine,path):
    if engine=='whistle':return whistle.transcribe(str(path),language='de')['text']
    boundary='benchmark-boundary'
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\nwhisper-large-v3-turbo-q8-crispasr\r\n--{boundary}\r\nContent-Disposition: form-data; name="language"\r\n\r\nde\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="clip.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode()+path.read_bytes()+f'\r\n--{boundary}--\r\n'.encode()
    return json.loads(post('/v1/audio/transcriptions',body,'multipart/form-data; boundary='+boundary))['text']
for engine in ['whistle','whisper']:transcribe(engine,ROOT/'00.wav')
results=[]
for repeat in range(3):
    for s in samples:
        for engine in (['whistle','whisper'] if repeat%2==0 else ['whisper','whistle']):
            start=time.perf_counter(); text=transcribe(engine,ROOT/f"{s['id']:02}.wav"); elapsed=time.perf_counter()-start
            row=dict(s,engine=engine,repeat=repeat,text=text,seconds=elapsed,errors=distance(norm(s['reference']),norm(text)),words=len(norm(s['reference'])))
            results.append(row); (ROOT/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2));print(engine,repeat,s['id'],round(elapsed,3),text,flush=True)
print('rss_peak_kib',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
