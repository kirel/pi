"""Summarize the recorded pair; reject mismatched inputs or incomplete arms."""
import json
from pathlib import Path
import statistics

root = Path(__file__).resolve().parent
def rows(name):
    return [json.loads(line) for line in (root / name).read_text().splitlines()]

general = {'gsq': rows('gsq-general.jsonl') + rows('gsq-long128.jsonl'),
           'ud': rows('ud-general.jsonl')}
ha = {arm: rows(arm + '-ha-low.jsonl') for arm in general}
for samples, key, count in [(general, lambda r: (r['id'], r['mode']), 153),
                            (ha, lambda r: (r['id'], r['seed']), 52)]:
    maps = {arm: {key(r): r for r in rs} for arm, rs in samples.items()}
    assert all(len(rs) == count for rs in samples.values())
    assert all(len(m) == count for m in maps.values())
    assert maps['gsq'].keys() == maps['ud'].keys()
    for k in maps['gsq']:
        assert maps['gsq'][k]['result']['prompt_sha256'] == maps['ud'][k]['result']['prompt_sha256'], k

summary = {}
for arm in general:
    graded = [r for r in general[arm] if r['result']['passed'] is not None]
    assert len(graded) == 147
    categories = {}
    for r in graded:
        c = categories.setdefault(r['category'], {'passed': 0, 'total': 0})
        c['passed'] += int(r['result']['passed'])
        c['total'] += 1
    speed = rows(arm + '-speed.jsonl')
    assert len(speed) == 8 and all(r['result']['cached_tokens'] <= 32 for r in speed)
    prefill = {}
    for length in (4096, 16384, 65536):
        rs = [r for r in speed if r['kind'] == 'prefill' and r['length'] == length]
        assert len(rs) == (1 if length == 65536 else 2)
        prefill[str(length)] = {'n': len(rs), 'ttft_s': statistics.median(r['result']['ttft_s'] for r in rs)}
    decode = [r for r in speed if r['kind'] == 'decode']
    assert len(decode) == 2
    rates = [r['result']['output_tokens_per_decode_s'] for r in decode]
    replies = [q for r in ha[arm] for q in r['result']['replies']]
    timings = [q['timings'] for q in replies]
    summary[arm] = {
        'general': {'passed': sum(r['result']['passed'] for r in graded), 'total': len(graded)},
        'categories': categories,
        'ha': {'passed': sum(r['result']['actions_pass'] for r in ha[arm]), 'total': len(ha[arm]),
               'dialog_median_s': statistics.median(r['result']['elapsed_s'] for r in ha[arm]),
               'cached_input_fraction': sum(q['usage'].get('prompt_tokens_details', {}).get('cached_tokens', 0) for q in replies) / sum(q['usage']['prompt_tokens'] for q in replies),
               'native_decode_tok_s': 1000 * sum(t['predicted_n'] for t in timings) / sum(t['predicted_ms'] for t in timings),
               'mtp_acceptance': sum(t['draft_n_accepted'] for t in timings) / sum(t['draft_n'] for t in timings),
               'completion_tokens': sum(q.get('usage', {}).get('completion_tokens', 0)
                                       for r in ha[arm] for q in r['result']['replies'])},
        'prefill': prefill,
        'decode': {'n': 2, 'median_tok_s': statistics.median(rates), 'min_tok_s': min(rates), 'max_tok_s': max(rates)},
        'cache': json.loads((root / (arm + '-cache.json')).read_text())['passed'],
        'vision': [r['passed'] for r in json.loads((root / (arm + '-vision.json')).read_text())],
    }
(root / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary, indent=2))
