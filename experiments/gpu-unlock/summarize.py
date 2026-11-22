#!/usr/bin/env python3
"""Summarize raw boot-arm measurements; retain thermal and correctness evidence."""
import csv, hashlib, json, statistics
from pathlib import Path
root=Path(__file__).parent/'results-2026-10-28'
summary={}
for arm in ('A','B','A2'):
    item={}
    gemm=root/f'{arm}-gemm.jsonl'
    if gemm.exists():
        item['gemm']=[json.loads(l) for l in gemm.read_text().splitlines() if l]
    path=root/f'{arm}-strata.jsonl'
    if path.exists():
        rows=[json.loads(l) for l in path.read_text().splitlines()]
        item['strata']={}
        for length in (4096,65536):
            group=[r for r in rows if r['kind']=='sample' and r['length']==length]
            if not group:continue
            samples=[]
            for r in group:
                data=list(csv.reader((root/f"{arm}-sample-{length}-{r['rep']}-gpu.csv").open()))
                samples.append({'rep':r['rep'],'prefill_tok_s':r['native']['prompt_tokens']/(r['native']['prompt_ms']/1000),
                    'decode_tok_s':r['native']['decode_tok_s'],'ttft_s':r['result']['ttft_s'],
                    'max_temperature_c':max(float(x[2]) for x in data),
                    'thermal_samples':sum(x[-1].strip()=='Active' for x in data),
                    'output_sha256':hashlib.sha256((r['result']['reasoning']+r['result']['answer']).encode()).hexdigest()})
            item['strata'][str(length)]={'samples':samples,**{k:statistics.median(s[k] for s in samples) for k in ('prefill_tok_s','decode_tok_s','ttft_s')}}
    summary[arm]=item
if summary.get('A',{}).get('strata') and summary.get('B',{}).get('strata'):
    summary['gain_percent']={n:{k:100*(b[k]/summary['A']['strata'][n][k]-1) for k in ('prefill_tok_s','decode_tok_s')}
        for n,b in summary['B']['strata'].items() if n in summary['A']['strata']}
    summary['paired_gain_percent']={}
    for n,b in summary['B']['strata'].items():
        if n not in summary['A']['strata']:continue
        baseline={s['rep']:s for s in summary['A']['strata'][n]['samples']}
        pairs=[{'rep':s['rep'],**{k:100*(s[k]/baseline[s['rep']][k]-1) for k in ('prefill_tok_s','decode_tok_s')}} for s in b['samples'] if s['rep'] in baseline]
        summary['paired_gain_percent'][n]=pairs
(root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
