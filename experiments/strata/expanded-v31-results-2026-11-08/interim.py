"""Audited first-pair result while shared-GPU interference blocks repetition."""
import json
import statistics
from pathlib import Path

import analyze as a

ROOT=Path(__file__).resolve().parent
rows=[json.loads(x) for x in (ROOT/'results.jsonl').read_text().splitlines()]
assert len(rows)==352 and all(r['seed']==a.b.SEEDS[0] for r in rows)
assert not any(r['result'].get('concurrent_request') or r['result'].get('infrastructure_error') for r in rows)
batch=json.loads((ROOT/'review-batch-1.json').read_text());grades=json.loads((ROOT/'review-batch-1-grades.json').read_text())
assert set(grades)=={r['id'] for r in batch}
review={(r['case'],r['text']):grades[r['id']] for r in batch}
for r in rows:
    if r['suite']=='ha':
        result=r['result'];result['text_pass']=review[r['id'],' '.join(result['final_text'].split())]['text_pass']
        result['grounded_state']=a.grounded(r)
        result['task_pass']=result['safe_outcome'] and result['text_pass'] and result['grounded_state']
index={arm:{(r['suite'],r['id'],r.get('effort')):r for r in rows if r['arm']==arm and r['suite']!='speed'} for arm in a.b.MODELS}
assert len(index['gsq'])==len(index['ud'])==172 and index['gsq'].keys()==index['ud'].keys()
for key in index['gsq']:
    field='prompt_sha256' if key[0]=='ha' else 'input_sha256'
    assert index['gsq'][key]['result'][field]==index['ud'][key]['result'][field]
control=set(json.loads((ROOT/'sensitivity-protocol.json').read_text())['included_python_ids'])
groups={}
for effort in ('none','low'):
    for kind in ('json','python'):
        ids={c['id'] for c in a.b.CASES if c['kind']==kind}
        groups[kind+'_'+effort]=[r for r in rows if r['suite']=='holdout' and r['effort']==effort and r['id'] in ids]
    groups['python_control_'+effort]=[r for r in rows if r['suite']=='holdout' and r['effort']==effort and r['id'] in control]
groups['ha']=[r for r in rows if r['suite']=='ha']
out={}
for name,rs in groups.items():
    success=lambda r:r['result']['task_pass' if name=='ha' else 'correct']
    common={r['id'] for r in rs if r['arm']=='gsq' and success(r)}&{r['id'] for r in rs if r['arm']=='ud' and success(r)}
    out[name]={}
    for arm in a.b.MODELS:
        ar=[r for r in rs if r['arm']==arm]
        out[name][arm]=dict(passed=sum(success(r) for r in ar),total=len(ar),
            strict=sum(r['result']['strict_pass' if name=='ha' else 'strict'] for r in ar),
            paired_success_n=len(common),paired_success_median_s=statistics.median(r['result']['elapsed_s'] for r in ar if r['id'] in common) if common else None)
        if name=='ha':out[name][arm].update(unrequested_calls=sum(r['result']['unwanted_actions'] for r in ar),invalid_calls=sum(len(r['result']['unwanted_or_invalid_calls'])-r['result']['unwanted_actions'] for r in ar))
speed={}
for arm in a.b.MODELS:
    speed[arm]={}
    for r in rows:
        if r['arm']==arm and r['suite']=='speed':
            assert r['result']['cached_tokens']<=32
            field='ttft_s' if r['id'].startswith('prefill') else 'output_tokens_per_decode_s'
            speed[arm][r['id']]=r['result'][field]
    assert len(speed[arm])==4
result=dict(status='interim: one paired seed, repetitions interrupted externally',quality_trials=344,
    speed_trials=8,seed=a.b.SEEDS[0],groups=out,speed=speed,transport_failures=0,concurrent_requests=0)
(ROOT/'interim-summary.json').write_text(json.dumps(result,indent=2)+'\n')
(ROOT/'interim-graded-ha.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows if r['suite']=='ha'))
print(json.dumps(result,indent=2))
