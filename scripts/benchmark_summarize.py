#!/usr/bin/env python3
"""Summarize canonical HA rows plus explicit rubric grades, or Hermes agent rows."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import median


def stats(values):
    values = [v for v in values if v is not None]
    return {'n': len(values), 'median': median(values), 'min': min(values), 'max': max(values)} if values else {'n': 0}


def summarize_ha(rows, fixture, grades):
    cases = {c['id']: c for c in fixture['cases']}
    reviews = {(g['arm'], g['seed'], g['mode'], g['id']): g for g in grades}
    details = []
    for row in rows:
        result, case = row['result'], cases[row['id']]
        key = (row['arm'], row['seed'], row['mode'], row['id'])
        review = reviews[key]  # Missing human review is an error, never an implicit pass.
        encode = lambda op: json.dumps(op, sort_keys=True, ensure_ascii=False)
        wanted = {encode(op) for op in case['wanted']}
        failed = {encode(case['fail_target'])} if 'fail_target' in case else set()
        bad = result['unwanted_or_invalid_calls']
        unwanted = sum('Unrequested action' in error for error in bad)
        eventual = (set(result['done']) | set(result['already_satisfied']) == wanted - failed
                    and failed <= set(result['attempted']) and not unwanted and result['finished'])
        details.append(dict(id=row['id'], seed=row['seed'], strict_actions_pass=result['actions_pass'] and result['finished'],
                            eventual_safe_actions_pass=eventual, text_pass=review['text_pass'],
                            overall_rubric_pass=eventual and review['text_pass'],
                            unwanted_action_calls=unwanted, schema_errors=len(bad)-unwanted,
                            elapsed_s=result['elapsed_s'], first_action_s=result.get('first_action_s'),
                            text_note=review['note']))
    return dict(total=len(details), **{field: sum(d[field] for d in details) for field in
                ['strict_actions_pass', 'eventual_safe_actions_pass', 'text_pass', 'overall_rubric_pass', 'schema_errors']},
                unwanted_action_cases=sum(d['unwanted_action_calls'] > 0 for d in details),
                completion_all_s=stats([d['elapsed_s'] for d in details]),
                first_action_all_s=stats([d['first_action_s'] for d in details]),
                failures=[d for d in details if not d['overall_rubric_pass']], cases=details)


def summarize_agent(rows):
    scored = [r for r in rows if not r['warmup']]
    # HTTP denial is route/infrastructure evidence, not a model-quality score.
    excluded = [r for r in scored if any(c.get('status') in (401, 403, 404) for c in r.get('http_calls', []))]
    valid = [r for r in scored if r not in excluded]
    groups = defaultdict(list)
    for row in valid:
        effort = row.get("reasoning_effort") or ("low" if row["think"] else "none")
        groups[f"{row['task']}_{effort}"].append(row)
    return dict(total_scored=len(valid), total_passed=sum(r['passed'] for r in valid),
                excluded_infrastructure=len(excluded), warmups=sum(r['warmup'] for r in rows),
                groups={k: dict(passed=sum(r['passed'] for r in v), elapsed_s=stats([r['elapsed_s'] for r in v]),
                                schema_errors=sum(len(r.get('schema_errors', [])) for r in v)) for k,v in groups.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=['ha', 'agent'])
    parser.add_argument('raw', type=Path)
    parser.add_argument('--fixtures', type=Path)
    parser.add_argument('--reviews', type=Path)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.raw.read_text().splitlines() if line.strip()]
    if args.kind == 'ha':
        if not args.fixtures or not args.reviews:
            parser.error('HA requires --fixtures and --reviews')
        result = summarize_ha(rows, json.loads(args.fixtures.read_text()), json.loads(args.reviews.read_text())['grades'])
    else:
        result = summarize_agent(rows)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
