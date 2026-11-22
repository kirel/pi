#!/usr/bin/env python3
"""Run the same cached container image on exactly the two 3090 UUIDs."""
import json,shlex,subprocess,sys
from pathlib import Path
root=Path(__file__).parent
arm=sys.argv[1]
assert arm in ('A','B','A2')
image='sha256:e0cfcfcb9b86e2c2d0d52a93689773f20f380cb8e050a24ce550c44f6f55c5eb'
argv=['docker','run','--rm','-i','--pull','never','--gpus','"device=GPU-c6f73144-d84f-a322-c5c0-32f97393fbbc,GPU-7566fbd0-a6b8-d750-7bb1-360da4feee1c"','--entrypoint','python3',image,'-']
with (root/'results-2026-10-28'/f'{arm}-gemm.jsonl').open('x') as out:
 subprocess.run(['ssh','daniel@192.168.50.10',shlex.join(argv)],input=(root/'gemm.py').read_text(),text=True,stdout=out,check=True)
rows=[json.loads(l) for l in (root/'results-2026-10-28'/f'{arm}-gemm.jsonl').read_text().splitlines()]
assert len(rows)==6
print([(r['gpu'],r['dtype'],round(r['median_tflops'],1)) for r in rows])
