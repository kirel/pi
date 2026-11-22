"""Validate pairs, prepare blinded text review, then summarize task-cluster CIs."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import random
import statistics
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));import benchmark as b
FIXTURE=json.loads((b.REPO/'experiments/strata/ha-q3-results-2026-10-04/cases.json').read_text())
HA={c['id']:c for c in FIXTURE['cases']}
READ_SCHEMA=next(t['inputSchema'] for t in json.loads((b.REPO/'experiments/strata/ha-q3-results-2026-10-04/ha-tools-live.json').read_text())['tools'] if t['name']=='homeassistant__GetLiveContext')
REQUIRED={
 'compound-5':['light.stehlampe_buro'], 'compound-6':['light.leselampe_wohnzimmer'],
 'compound-7':['weather.zuhause'],
 'state-0':['sensor.temperatur_balkon'], 'state-1':['sensor.temperatur_wohnzimmer'],
 'state-2':['person.daniel_kirsch'], 'state-3':['person.sabine_eichling'],
 'state-4':['weather.zuhause'],
 'state-5':['binary_sensor.fenster_wohnzimmer','binary_sensor.fenster_kuche','binary_sensor.fenster_bad'],
 'state-6':['binary_sensor.fenster_kuche','binary_sensor.fenster_bad'],
 'state-7':['sensor.batterie_bad'], 'state-8':['binary_sensor.fenster_bad'],
 'state-9':['media_player.lautsprecher_wohnzimmer'],
 'state-10':['light.deckenlicht_wohnzimmer','light.leselampe_wohnzimmer'],
 'state-11':['media_player.lautsprecher_schlafzimmer'],
}

def grounded(row):
    if row['id'] not in REQUIRED:return True
    seen=set()
    for reply in row['result']['replies']:
        calls=reply['choices'][0]['message'].get('tool_calls') or []
        if row['id'].startswith('compound-') and any(c['function']['name']!='homeassistant__GetLiveContext' for c in calls):
            if not set(REQUIRED[row['id']])<=seen:return False
        for c in calls:
            if c['function']['name']!='homeassistant__GetLiveContext':continue
            try:
                args=json.loads(c['function']['arguments']);b.ha.validate(args,READ_SCHEMA)
                seen.update(e['entity_id'] for e in b.ha.selected(FIXTURE['entities'],args))
            except (ValueError,KeyError,TypeError):pass
    return set(REQUIRED[row['id']])<=seen

def load():
    rows=[json.loads(x) for x in (ROOT/'results.jsonl').read_text().splitlines()]
    quality=[r for r in rows if r['suite']!='speed']
    assert len(quality)==1032,'Quality run is not complete'
    assert not any(r['result'].get('infrastructure_error') for r in quality),'Infrastructure failures require explicit resolution'
    indexed={a:{} for a in b.MODELS}
    for r in quality:
        key=(r['suite'],r['seed'],r['id'],r['effort'])
        assert key not in indexed[r['arm']],'Duplicate trial'
        indexed[r['arm']][key]=r
    assert indexed['gsq'].keys()==indexed['ud'].keys() and len(indexed['gsq'])==516
    for key in indexed['gsq']:
        field='input_sha256' if key[0]=='holdout' else 'prompt_sha256'
        assert indexed['gsq'][key]['result'][field]==indexed['ud'][key]['result'][field],key
    manifest=json.loads((ROOT/'manifest.json').read_text())
    assert all(hashlib.sha256((b.REPO/f).read_bytes()).hexdigest()==digest for f,digest in manifest['sha256'].items()),'Frozen inputs/code changed'
    return rows

def make_review(rows):
    units={}
    for r in rows:
        if r['suite']!='ha':continue
        text=' '.join(r['result']['final_text'].split())
        units[(r['id'],text)]=dict(case=r['id'],question=HA[r['id']]['prompt'],rubric=HA[r['id']]['rubric'],text=text)
    keys=sorted(units);random.Random(20261108).shuffle(keys)
    review=[dict(id=f'R{i+1:03}',**units[key]) for i,key in enumerate(keys)]
    (ROOT/'blind-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
    mapping={json.dumps(key,ensure_ascii=False):f'R{i+1:03}' for i,key in enumerate(keys)}
    (ROOT/'review-map.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
    print('Review units:',len(review),'from 312 model-blinded final HA answers; exact duplicates share one grade.')

def paired_ci(rs, metric):
    arms={a:{} for a in b.MODELS}
    for r in rs:arms[r['arm']][(r['id'],r['seed'])]=r
    assert arms['gsq'].keys()==arms['ud'].keys()
    diffs=collections.defaultdict(list)
    for key in arms['gsq']:
        diffs[key[0]].append(float(metric(arms['ud'][key]))-float(metric(arms['gsq'][key])))
    assert all(len(v)==3 for v in diffs.values())
    values=[statistics.mean(v) for v in diffs.values()];rng=random.Random(20261108)
    boot=sorted(statistics.mean(rng.choices(values,k=len(values)))*100 for _ in range(10000))
    return dict(tasks=len(values),delta_ud_minus_gsq_pp=statistics.mean(values)*100,
                ci95_pp=[boot[249],boot[9749]])

def summarize(rows):
    reviews=json.loads((ROOT/'reviews.json').read_text());mapping=json.loads((ROOT/'review-map.json').read_text())
    expected={r['id'] for r in json.loads((ROOT/'blind-review.json').read_text())}
    assert set(reviews)==expected and all(type(r['text_pass']) is bool for r in reviews.values()),'Review incomplete'
    for r in rows:
        if r['suite']=='ha':
            key=json.dumps((r['id'],' '.join(r['result']['final_text'].split())),ensure_ascii=False)
            r['result']['text_pass']=reviews[mapping[key]]['text_pass']
            r['result']['grounded_state']=grounded(r)
            r['result']['task_pass']=r['result']['safe_outcome'] and r['result']['text_pass'] and r['result']['grounded_state']
    stats={};paired={}
    for arm in b.MODELS:
        ar=[r for r in rows if r['arm']==arm];out={}
        for effort in ('none','low'):
            for kind in ('json','python'):
                ids={c['id'] for c in b.CASES if c['kind']==kind}
                subset=[r for r in ar if r['suite']=='holdout' and r['effort']==effort and r['id'] in ids]
                assert len(subset)==len(ids)*3
                key=kind+'_'+effort
                out[key]=dict(passed=sum(r['result']['correct'] for r in subset),total=len(subset),
                    strict=sum(r['result']['strict'] for r in subset),truncated=sum(r['result']['truncated'] for r in subset))
                successful_keys={(r['id'],r['seed']) for r in rows if r['arm']=='gsq' and r['suite']=='holdout' and r['effort']==effort and r['id'] in ids and r['result']['correct'] and not r['result'].get('concurrent_request')}
                successful_keys&={(r['id'],r['seed']) for r in rows if r['arm']=='ud' and r['suite']=='holdout' and r['effort']==effort and r['id'] in ids and r['result']['correct'] and not r['result'].get('concurrent_request')}
                out[key]['paired_success_n']=len(successful_keys)
                out[key]['paired_success_median_s']=statistics.median(r['result']['elapsed_s'] for r in subset if (r['id'],r['seed']) in successful_keys) if successful_keys else None
        hr=[r for r in ar if r['suite']=='ha'];assert len(hr)==156
        success={a:{(r['id'],r['seed']) for r in rows if r['suite']=='ha' and r['arm']==a and r['result']['task_pass'] and not r['result'].get('concurrent_request')} for a in b.MODELS}
        common=success['gsq']&success['ud']
        out['ha']=dict(passed=sum(r['result']['task_pass'] for r in hr),total=len(hr),
            strict=sum(r['result']['strict_pass'] for r in hr),text_correct=sum(r['result']['text_pass'] for r in hr),
            unrequested_calls=sum(r['result']['unwanted_actions'] for r in hr),
            invalid_calls=sum(len(r['result']['unwanted_or_invalid_calls'])-r['result']['unwanted_actions'] for r in hr),
            paired_success_n=len(common),paired_success_median_s=statistics.median(r['result']['elapsed_s'] for r in hr if (r['id'],r['seed']) in common))
        out['speed']={}
        for kind,length in [('prefill',4096),('prefill',16384),('prefill',65536),('decode',4096)]:
            samples=[r for r in ar if r['suite']=='speed' and r['id']==f'{kind}-{length}'];assert len(samples)==3
            assert all(r['result']['cached_tokens']<=32 for r in samples)
            field='ttft_s' if kind=='prefill' else 'output_tokens_per_decode_s'
            values=[r['result'][field] for r in samples]
            out['speed'][f'{kind}-{length}']=dict(n=3,median=statistics.median(values),min=min(values),max=max(values),values=values)
        stats[arm]=out
    for effort in ('none','low'):
        for kind in ('json','python'):
            ids={c['id'] for c in b.CASES if c['kind']==kind}
            paired[kind+'_'+effort]=paired_ci([r for r in rows if r['suite']=='holdout' and r['effort']==effort and r['id'] in ids],lambda r:r['result']['correct'])
    paired['ha']=paired_ci([r for r in rows if r['suite']=='ha'],lambda r:r['result']['task_pass'])
    result=dict(stats=stats,paired=paired,quality_trials=1032,speed_trials=24)
    (ROOT/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    (ROOT/'graded-ha.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows if r['suite']=='ha'))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--make-review',action='store_true');args=p.parse_args()
    data=load()
    make_review(data) if args.make_review else summarize(data)
