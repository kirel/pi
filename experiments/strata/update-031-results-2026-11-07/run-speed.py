"""Bounded paired probe; run each arm alone, with downloads paused or finished."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import benchmark_flash_prefill as speed

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--model', required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
base = 'http://192.168.50.10:9292/upstream/' + a.model
corpus = json.loads(Path(__file__).with_name('speed-corpus.json').read_text())

def fetch(path):
    with speed.request(base, path) as response:
        return json.load(response)

with a.output.open('x') as out:
    for kind, length, rep in [('warmup', 4096, 0), ('prefill', 4096, 0),
                              ('prefill', 4096, 1), ('prefill', 16384, 0),
                              ('prefill', 16384, 1), ('prefill', 65536, 0),
                              ('decode', 4096, 0), ('decode', 4096, 1)]:
        deadline = time.monotonic() + 600
        while True:
            temps = subprocess.check_output(['ssh', 'daniel@192.168.50.10',
                'nvidia-smi', '-i', '0,1', '--query-gpu=temperature.gpu',
                '--format=csv,noheader,nounits'], text=True)
            if max(map(int, temps.split())) <= 70:
                break
            assert time.monotonic() < deadline, 'GPUs did not cool below 70 C'
            time.sleep(5)
        assert fetch('/v1/status')['activity']['in_flight'] == 0
        before = fetch('/metrics')
        case = next(c for c in corpus if c['length'] == length and c['rep'] == rep)
        case = {**case, 'seed': case['seed'] + 202611070000 +
                {'warmup': 1000000, 'prefill': 0, 'decode': 2000000}[kind]}
        result = speed.generate(base, a.model, case, 512 if kind == 'decode' else 0)
        after = fetch('/metrics')
        assert after['totals']['requests'] == before['totals']['requests'] + 1, 'Concurrent request'
        native = after['requests'][0]
        assert native['prompt_tokens'] == result['prompt_tokens']
        assert native['reused'] == result['cached_tokens'] <= 32, 'Cached prompt'
        row = dict(kind=kind, length=length, rep=rep, model=a.model, result=result, native=native)
        out.write(json.dumps(row, ensure_ascii=False) + '\n')
        out.flush()
        print(kind, length, rep, 'TTFT', round(result['ttft_s'], 2),
              'decode', native['decode_tok_s'], flush=True)
