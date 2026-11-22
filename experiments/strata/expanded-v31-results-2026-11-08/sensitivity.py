"""Report the declared Python-input sensitivity without changing primary grades."""
import collections
import json
from pathlib import Path
import statistics

import analyze as a

ROOT=Path(__file__).resolve().parent
protocol=json.loads((ROOT/'sensitivity-protocol.json').read_text())
ids=set(protocol['included_python_ids']);assert len(ids)==14
rows=a.load();out={}
for effort in ('none','low'):
    subset=[r for r in rows if r['suite']=='holdout' and r['effort']==effort and r['id'] in ids]
    assert len(subset)==84
    out[effort]={arm:dict(passed=sum(r['result']['correct'] for r in subset if r['arm']==arm),
        total=42) for arm in a.b.MODELS}
    out[effort]['paired']=a.paired_ci(subset,lambda r:r['result']['correct'])
(ROOT/'sensitivity.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
