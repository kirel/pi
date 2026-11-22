"""Run the four remaining blocks using the unchanged, frozen benchmark code.

The interrupted UD seed-2 block is repeated in full. Output is a separate raw
segment; only an audited concatenation becomes the final results.jsonl.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

import benchmark as b

ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'manifest.json').read_text())
assert all(hashlib.sha256((b.REPO/f).read_bytes()).hexdigest()==h for f,h in manifest['sha256'].items())
raw=(ROOT/'results.jsonl').read_text().splitlines();assert len(raw)==352
assert all(json.loads(x)['seed']==b.SEEDS[0] for x in raw)
paths=[line.split(maxsplit=1)[1].strip() for line in (ROOT/'profiles-before.txt').read_text().splitlines()]
profiles=b.ssh(['sha256sum',*paths],capture_output=True,text=True,check=True).stdout
assert profiles==(ROOT/'profiles-before.txt').read_text()
number=2
while (ROOT/f'segment-{number}').exists():number+=1
segment=ROOT/f'segment-{number}';segment.mkdir()
assert not (segment/'results.jsonl').exists()
remaining=b.BLOCKS[2:]
(segment/'manifest.json').write_text(json.dumps(dict(started_at=time.time(),blocks=remaining,
    frozen_benchmark_sha256=hashlib.sha256((ROOT/'benchmark.py').read_bytes()).hexdigest(),
    reason='Repeat the externally interrupted block in full, then finish the remaining blocks.',
    deviation='UD seed-2 now starts from a fresh model load instead of a consecutive warm block.'),indent=2)+'\n')
b.ROOT=segment;b.BLOCKS=remaining
sys.argv=[str(ROOT/'benchmark.py')]
b.main()
