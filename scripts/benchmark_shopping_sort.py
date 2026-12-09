#!/usr/bin/env python3
"""Benchmark the n8n shopping sorter contract against an OpenAI-compatible model.

Sends synthetic items in production-sized batches through the exact request of
scripts/shopping/sort_prompt.py and scores section accuracy, split into
rule-driven and general-knowledge cases. Writes rows.jsonl, summary.json and
manifest.json into --out.

  LITELLM_API_KEY=... uv run python scripts/benchmark_shopping_sort.py \
      --model home-shopping --out experiments/shopping-sort/<date>/<model>
"""
import argparse
import hashlib
import json
import os
import random
import statistics
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'shopping'))
from sort_prompt import MAX_ITEMS, PROTOCOL, build_request  # noqa: E402

FIXTURE = HERE / 'shopping' / 'sort_cases.json'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def call(base_url, key, body, timeout):
    req = urllib.request.Request(f'{base_url.rstrip("/")}/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--model', default='home-shopping')
    ap.add_argument('--base-url', default='https://litellm.kirelabs.org/v1')
    ap.add_argument('--repeats', type=int, default=3)
    ap.add_argument('--batch', type=int, default=MAX_ITEMS, help=f'items per request (production cap: {MAX_ITEMS})')
    ap.add_argument('--seed', type=int, default=20261209)
    ap.add_argument('--max-tokens', type=int, default=6000)
    ap.add_argument('--timeout', type=float, default=600)
    ap.add_argument('--extra-body', default='{}', help='JSON merged into every request')
    ap.add_argument('--allow-cache', action='store_true', help='do not send LiteLLM cache bypass (direct engine)')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    key = os.environ.get('LITELLM_API_KEY')
    if not key:
        sys.exit('LITELLM_API_KEY is not set')
    fx = json.loads(FIXTURE.read_text())
    assert fx['protocol'] == PROTOCOL, (fx['protocol'], PROTOCOL)
    extra = json.loads(args.extra_body)
    cases = {c['id']: c for c in fx['cases']}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    rows, requests = [], []
    started = datetime.now(timezone.utc)

    for rep in range(args.repeats):
        order = list(cases)
        rng.shuffle(order)
        for b in range(0, len(order), args.batch):
            ids = order[b:b + args.batch]
            body = build_request(args.model, fx['sections'], fx['rules'], fx['examples'],
                                 [cases[i] for i in ids], max_tokens=args.max_tokens)
            if not args.allow_cache:
                body['cache'] = {'no-cache': True}  # repeats must reach the model, not LiteLLM's response cache
            body.update(extra)
            t0 = time.monotonic()
            got, error, usage, finish = {}, None, {}, None
            try:
                resp = call(args.base_url, key, body, args.timeout)
                usage = resp.get('usage') or {}
                finish = resp['choices'][0].get('finish_reason')
                content = resp['choices'][0]['message'].get('content') or ''
                parsed = json.loads(content)
                for a in parsed['assignments']:
                    got.setdefault(a['id'], a['section'])
            except Exception as e:  # noqa: BLE001 - every failure is a scored outcome
                error = f'{type(e).__name__}: {e}'[:300]
            latency = time.monotonic() - t0
            requests.append({'repeat': rep, 'batch': ids, 'latency_s': round(latency, 2), 'error': error, 'finish_reason': finish,
                             'prompt_tokens': usage.get('prompt_tokens'),
                             'completion_tokens': usage.get('completion_tokens')})
            for i in ids:
                c = cases[i]
                section = got.get(i)
                rows.append({'repeat': rep, 'id': i, 'kind': c['kind'], 'artikel': c['artikel'],
                             'accept': c['accept'], 'got': section, 'missing': section is None,
                             'correct': section in c['accept'], 'error': error})
            ok = sum(r['correct'] for r in rows[-len(ids):])
            print(f'rep {rep} batch {b // args.batch:2d}: {ok}/{len(ids)} {latency:6.1f}s'
                  + (f'  ERROR {error}' if error else ''), flush=True)

    def acc(sel):
        return round(sum(r['correct'] for r in sel) / len(sel), 4) if sel else None

    lat = [r['latency_s'] for r in requests if not r['error']]
    per_case = {}
    for r in rows:
        per_case.setdefault(r['id'], []).append(r)
    failures = {i: sorted({str(r['got']) for r in rs if not r['correct']})
                for i, rs in per_case.items() if any(not r['correct'] for r in rs)}
    summary = {
        'protocol': PROTOCOL, 'model': args.model, 'repeats': args.repeats, 'batch': args.batch,
        'cases': len(cases), 'scored': len(rows),
        'accuracy': acc(rows),
        'accuracy_rule': acc([r for r in rows if r['kind'] == 'rule']),
        'accuracy_general': acc([r for r in rows if r['kind'] == 'general']),
        'stable_cases': sum(len({str(r['got']) for r in rs}) == 1 for rs in per_case.values()),
        'missing_assignments': sum(r['missing'] for r in rows),
        'request_errors': sum(bool(r['error']) for r in requests),
        'requests': len(requests),
        'latency_s': {'median': round(statistics.median(lat), 2), 'p90': round(sorted(lat)[int(0.9 * (len(lat) - 1))], 2),
                      'max': max(lat)} if lat else None,
        'completion_tokens_median': statistics.median([r['completion_tokens'] for r in requests
                                                       if r['completion_tokens'] is not None] or [0]),
        'failures': {i: {'artikel': cases[i]['artikel'], 'accept': cases[i]['accept'], 'got': g,
                         'wrong': sum(not r['correct'] for r in per_case[i])} for i, g in failures.items()},
    }
    manifest = {
        'protocol': PROTOCOL, 'started': started.isoformat(timespec='seconds'),
        'finished': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'model': args.model, 'base_url': args.base_url, 'seed': args.seed, 'repeats': args.repeats,
        'batch': args.batch, 'max_tokens': args.max_tokens, 'extra_body': extra,
        'litellm_cache_bypass': not args.allow_cache,
        'fixture': {'path': str(FIXTURE.relative_to(HERE.parent)), 'sha256': sha256(FIXTURE)},
        'harness': {'path': 'scripts/benchmark_shopping_sort.py', 'sha256': sha256(__file__),
                    'sort_prompt_sha256': sha256(HERE / 'shopping' / 'sort_prompt.py')},
    }
    with (out / 'rows.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    with (out / 'requests.jsonl').open('w') as f:
        for r in requests:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: summary[k] for k in ('accuracy', 'accuracy_rule', 'accuracy_general', 'stable_cases',
                                              'request_errors', 'latency_s')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
