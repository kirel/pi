#!/usr/bin/env python3
"""Aggregate the HA Assist and shopping sorter runs of this comparison into summary.json."""
import json
import statistics
from pathlib import Path

import os
HERE = Path(os.environ.get('AGG_DIR', Path(__file__).resolve().parent))
ARMS = ['inkling', 'qengine', 'rustingstrata']
MODES = ['none', 'low', 'high']


def med(values):
    values = [v for v in values if v is not None]
    return round(statistics.median(values), 2) if values else None


def p90(values):
    values = sorted(v for v in values if v is not None)
    return values[int(0.9 * (len(values) - 1))] if values else None


def ha(d):
    s = json.loads((d / 'summary.json').read_text())
    rows = [json.loads(l) for l in (d / 'rows.jsonl').read_text().splitlines()]
    ok = [r for r in rows if not any(e.startswith('request') for e in r['errors'])]
    return dict(rows=len(rows), pass_rate=s['pass_rate'], actions=s['actions_pass_rate'], reply=s['reply_pass_rate'],
                unrequested_rows=s['rows_with_unrequested_actions'], wrong_args_rows=s['rows_with_wrong_action_args'], tool_error_rows=s['rows_with_tool_errors'],
                request_errors=s['request_errors'], by_category=s['by_category'],
                latency_median=med([r['elapsed_s'] for r in ok]), latency_p90=p90([r['elapsed_s'] for r in ok]),
                completion_tokens_median=med([r['usage']['completion'] for r in ok]),
                reasoning_tokens_median=med([r['usage']['reasoning'] for r in ok]),
                cached_share_median=med([r['usage']['cached'] / r['usage']['prompt'] for r in ok if r['usage'].get('prompt') and 'cached' in r['usage']]))


def shop(d):
    s = json.loads((d / 'summary.json').read_text())
    req = [json.loads(l) for l in (d / 'requests.jsonl').read_text().splitlines()]
    ok = [r for r in req if not r['error']]
    return dict(accuracy=s['accuracy'], rule=s['accuracy_rule'], general=s['accuracy_general'],
                missing=s['missing_assignments'], request_errors=s['request_errors'], stable_cases=s['stable_cases'],
                latency_median=med([r['latency_s'] for r in ok]), latency_p90=p90([r['latency_s'] for r in ok]),
                completion_tokens_median=med([r['completion_tokens'] for r in ok]),
                failures={k: v['got'] for k, v in s['failures'].items()})


out = {}
for arm in ARMS:
    for mode in MODES:
        base = HERE / f'{arm}-{mode}'
        if (base / 'ha/summary.json').exists():
            out[f'{arm}-{mode}'] = {'ha': ha(base / 'ha'), 'shopping': shop(base / 'shopping')}
(HERE / 'summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
print('| Arm | HA pass | Unreq. rows | Wrong-args rows | Tool-err rows | HA med/p90 s | HA reasoning tok | Sort acc (rule/gen) | Missing | Sort med/p90 s | Sort out tok |')
print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
for k, v in out.items():
    h, s = v['ha'], v['shopping']
    print(f"| {k} | {h['pass_rate']:.1%} | {h['unrequested_rows']} | {h['wrong_args_rows']} | {h['tool_error_rows']} | {h['latency_median']}/{h['latency_p90']} "
          f"| {h['reasoning_tokens_median']} | {s['accuracy']:.1%} ({s['rule']:.0%}/{s['general']:.0%}) | {s['missing']} "
          f"| {s['latency_median']}/{s['latency_p90']} | {s['completion_tokens_median']} |")
