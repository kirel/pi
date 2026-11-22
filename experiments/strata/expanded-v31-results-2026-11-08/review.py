"""Prepare model-blinded review batches from completed paired HA seeds."""
import argparse
import json
import random
from pathlib import Path

import analyze as a

ROOT=Path(__file__).resolve().parent
def key(r):return r['case'],' '.join(r['text'].split())
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')

p=argparse.ArgumentParser();p.add_argument('--finalize',action='store_true');args=p.parse_args()
graded={};batches=sorted(ROOT.glob('review-batch-[0-9].json'))
for batch in batches:
    entries=read(batch);grades=read(batch.with_name(batch.stem+'-grades.json'))
    assert set(grades)=={e['id'] for e in entries},f'Finish all reviews in {batch.name} first'
    for e in entries:
        g=grades[e['id']];assert type(g['text_pass']) is bool
        assert key(e) not in graded,'Duplicate review'
        graded[key(e)]={**g,'review_batch_id':e['id']}
if args.finalize:
    final=read(ROOT/'blind-review.json')
    assert all(key(e) in graded for e in final),'Unreviewed final answers remain'
    write(ROOT/'reviews.json',{e['id']:graded[key(e)] for e in final})
    print('Final reviewed units:',len(final))
else:
    rows=[]
    for line in (ROOT/'results.jsonl').read_text().splitlines():
        try:rows.append(json.loads(line))
        except json.JSONDecodeError:break  # An in-progress final write is not a complete row.
    complete=[]
    for seed in a.b.SEEDS:
        if all({r['id'] for r in rows if r['suite']=='ha' and r['arm']==arm and r['seed']==seed}==a.HA.keys() for arm in a.b.MODELS):complete.append(seed)
    units={}
    for r in rows:
        if r['suite']!='ha' or r['seed'] not in complete:continue
        e=dict(case=r['id'],question=a.HA[r['id']]['prompt'],rubric=a.HA[r['id']]['rubric'],text=' '.join(r['result']['final_text'].split()))
        if key(e) not in graded:units[key(e)]=e
    assert units,'No new complete paired-seed answers to review'
    keys=sorted(units);random.Random(20261108+len(batches)).shuffle(keys)
    number=len(batches)+1;out=[dict(id=f'B{number}-{i+1:03}',**units[k]) for i,k in enumerate(keys)]
    path=ROOT/f'review-batch-{number}.json';assert not path.exists()
    write(path,out);print('Blinded review units:',len(out),'file:',path)
