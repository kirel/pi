"""Prove identical measured inputs; save hashes and counts, not personal data."""
import pathlib,json,hashlib,collections
R=pathlib.Path(__file__).resolve().parent
def load(name):return [json.loads(l) for l in (R/name).read_text().splitlines() if l.strip()]
def micro(name):return {(r['target'],r['rep'],r['think'],r['concurrency'],r['cache']):r for r in load(name+'-raw.jsonl') if 'target' in r}
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,default=str).encode()).hexdigest()
checks=[]
for base,candidate in [('baseline-production-main','candidate-fast'),('baseline-production-main','candidate-long-production-main'),('baseline','candidate-long'),('baseline','baseline-capacity-clean')]:
 if not (R/(candidate+'-raw.jsonl')).exists():continue
 a=micro(base);b=micro(candidate);shared=sorted(a.keys()&b.keys());exact=0;lengths=0
 for k in shared:
  x=a[k]['results'];y=b[k]['results'];exact+=len(x)==len(y) and [v['payload_sha256'] for v in x]==[v['payload_sha256'] for v in y]
  lengths+= [v.get('usage',{}).get('prompt_tokens') for v in x]==[v.get('usage',{}).get('prompt_tokens') for v in y]
 checks.append({'baseline':base,'candidate':candidate,'shared_cells':len(shared),'identical_payload_hash_cells':exact,'identical_actual_prompt_length_cells':lengths})
def native(name):return {(r['task'],r['think'],r['rep']):r for r in load('agent/'+name+'-agent-raw.jsonl') if not r.get('warmup')}
a=native('baseline');native_checks=[]
for arm in ['candidate','candidate-long-bridge']:
 if not (R/'agent'/(arm+'-agent-raw.jsonl')).exists():continue
 b=native(arm);shared=a.keys()&b.keys();out=[]
 for k in sorted(shared):
  x=a[k]['calls'][0];y=b[k]['calls'][0]
  out.append({'task':k[0],'think':k[1],'rep':k[2],'identical_first_payload':x['payload']==y['payload'],'identical_tools_hash':x['tools_sha256']==y['tools_sha256'],'payload_sha256':x['payload_sha256'],'tools_sha256':x['tools_sha256'],'initial_instructions_sha256':digest(x['payload'].get('instructions'))})
 native_checks.append({'candidate':arm,'shared_runs':len(shared),'checks':out})
validity=[]
for f in sorted(R.glob('*-raw.jsonl')):
 for r in load(f.name):
  if 'target' not in r:continue
  prompt=sum(x.get('usage',{}).get('prompt_tokens',0) for x in r['results']);output=sum(x.get('usage',{}).get('completion_tokens',0) for x in r['results']);m=r.get('metrics_delta',{})
  if r.get('busy_before') or abs(m.get('vllm:prompt_tokens_total',0)-prompt)>1 or abs(m.get('vllm:generation_tokens_total',0)-output)>2:validity.append({'file':f.name,'target':r['target'],'rep':r['rep'],'think':r['think'],'C':r['concurrency'],'cache':r['cache'],'busy_before':r['busy_before'],'prompt_counter_difference':m.get('vllm:prompt_tokens_total',0)-prompt,'output_counter_difference':m.get('vllm:generation_tokens_total',0)-output})
result={'micro':checks,'native':native_checks,'contaminated_engine_counter_cells':validity,'notes':['Native follow-ups use real generated tool histories, so later inputs intentionally diverge.','Baseline-capacity-clean repeats old 240K cases with foreign request interference.','Exact payload equality does not make different checkpoints/KV or API bridge a pure runtime A/B.']}
(R/'comparability.json').write_text(json.dumps(result,indent=2));print('COMPARABILITY',[(c['candidate'],c['identical_payload_hash_cells'],c['shared_cells']) for c in checks], 'native',[(c['candidate'],c['shared_runs']) for c in native_checks], 'contaminated',len(validity))
assert all(c['shared_cells']==c['identical_payload_hash_cells']==c['identical_actual_prompt_length_cells'] for c in checks)
assert all(x['identical_first_payload'] and x['identical_tools_hash'] for c in native_checks for x in c['checks'])
