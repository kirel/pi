import json,re,statistics
from pathlib import Path
p=Path(__file__).parent
rows=json.loads((p/'results.json').read_text())
def norm(t):
 t=t.lower().replace('%',' prozent').replace('kw',' kilowatt')
 for a,b in [('68','achtundsechzig'),('30','dreißig'),('22','zweiundzwanzig'),('20','zwanzig'),('11','elf')]:t=t.replace(a,b)
 return re.sub(r'[^\w\s]','',t).split()
def dist(a,b):
 r=list(range(len(b)+1))
 for i,x in enumerate(a,1):
  s=[i]
  for j,y in enumerate(b,1):s.append(min(s[-1]+1,r[j]+1,r[j-1]+(x!=y)))
  r=s
 return r[-1]
assert norm('30%')==norm('dreißig Prozent')
assert dist(['a'],['b'])==1
out={}
for e in ['whistle','whisper']:
 rr=[r for r in rows if r['engine']==e]; times=sorted(r['seconds'] for r in rr)
 out[e]={'calls':len(rr),'median_ms':statistics.median(times)*1000,'p95_ms':times[int(.95*(len(times)-1))]*1000,'realtime_factor':sum(r['duration'] for r in rr)/sum(times),'normalized_wer_percent':100*sum(dist(norm(r['reference']),norm(r['text'])) for r in rr)/sum(len(norm(r['reference'])) for r in rr),'raw_wer_percent':100*sum(r['errors'] for r in rr)/sum(r['words'] for r in rr)}
print(json.dumps(out,indent=2));(p/'summary.json').write_text(json.dumps(out,indent=2))
for r in rows:
 if r['repeat']==0:print(r['engine'],r['id'],r['text'])
