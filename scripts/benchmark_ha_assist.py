#!/usr/bin/env python3
"""Preliminary Home Assistant Assist suite (ha-assist/v0).

Replays the production Assist request shape (current agent prompt, HA's
generated context with a synthetic home, 70 tool schemas, injected
time message, temperature 0.3) and simulates every tool. Device intents act on
the synthetic home and are scored by the resulting state; all other actions by
argument matchers; replies by simple checks. Nothing touches real devices.

  LITELLM_API_KEY=... uv run python scripts/benchmark_ha_assist.py \
      --model home-ha --out experiments/ha-assist/<date>/<alias>
"""
import argparse
import copy
import hashlib
import json
import os
import re
import statistics
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / 'ha_assist'
PROTOCOL = 'ha-assist/v0.2'
LEGACY = 'ha-assist/v0.1'
MAX_ROUNDS = 6
READ_ONLY = {'homeassistant__GetLiveContext', 'intent__HassTimerStatus', 'get_weather_forecast', 'calendar__get_events',
             'todo__get_items', 'shopping-assist-mcp__shopping_snapshot', 'script__musik_suchen',
             'media_player__search_media', 'script__mealie_rezepte_suchen', 'search_web', 'search_wikipedia'}
DEVICE = {'intent__HassTurnOn', 'intent__HassTurnOff', 'light__HassLightSet', 'intent__HassSetPosition',
          'media_player__HassSetVolume', 'media_player__HassSetVolumeRelative', 'media_player__HassMediaPause',
          'media_player__HassMediaUnpause', 'media_player__HassMediaNext', 'media_player__HassMediaPrevious',
          'media_player__HassMediaPlayerMute', 'media_player__HassMediaPlayerUnmute'}
TOOL_DOMAIN = {'light__HassLightSet': 'light', 'intent__HassSetPosition': 'cover'}
ATTRS = ('state', 'brightness', 'position', 'volume_level', 'color')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------- fixture --------------------------------------------------------------------------------------------

def domain(e):
    return e['id'].split('.')[0]


def overview(entities, live=False):
    lines = []
    for e in entities:
        lines.append(f"- names: {', '.join(e['names'])}")
        lines.append(f"  domain: {domain(e)}")
        if live:
            lines.append(f"  state: '{e['state']}'")
        if e.get('area'):
            lines.append(f"  areas: {e['area']}")
        if live:
            attrs = {k: e[k] for k in ('brightness', 'position', 'volume_level', 'unit') if k in e}
            if attrs:
                lines.append('  attributes:')
                lines += [f'    {k}: {v}' for k, v in attrs.items()]
    return '\n'.join(lines)


def system_prompt(home, prompt):
    sat = home['satellite']
    return (prompt.rstrip() + '\n\nStatic Context: An overview of the areas and the devices in this smart home:\n'
            + overview(home['entities']) + '\n\n' + home['ha_tail'].format(area=sat['area'], floor=sat['floor']))


# ---------- matching --------------------------------------------------------------------------------------------

def fold(v):
    return v.strip().casefold() if isinstance(v, str) else v


def match(spec, value):
    if isinstance(spec, dict):
        if spec.get('absent'):
            return value in (None, '', [])
        if value is None:
            return False
        if 're' in spec:
            vals = value if isinstance(value, list) else [value]
            return any(re.search(spec['re'], str(v), re.I | re.S) for v in vals)
        if 'only' in spec:
            return isinstance(value, list) and sorted(map(fold, value)) == sorted(map(fold, spec['only']))
        if 'any' in spec:
            return any(match(s, value) for s in spec['any'])
        if 'lt' in spec:
            return isinstance(value, (int, float)) and value < spec['lt']
        if 'gt' in spec:
            return isinstance(value, (int, float)) and value > spec['gt']
        raise ValueError(f'bad matcher {spec}')
    if isinstance(value, list):
        return fold(spec) in [fold(v) for v in value]
    return fold(spec) == fold(value)


def args_match(spec, args):
    for key, want in (spec or {}).items():
        if key == '$duration':
            got = sum(int(args.get(k) or 0) * m for k, m in (('hours', 3600), ('minutes', 60), ('seconds', 1)))
            if got != want:
                return False
        elif not match(want, args.get(key)):
            return False
    return True


def validate(value, schema):
    for sub in schema.get('allOf', []):
        validate(value, sub)
    if 'anyOf' in schema:
        errors = []
        for sub in schema['anyOf']:
            try:
                return validate(value, sub)
            except ValueError as exc:
                errors.append(str(exc))
        raise ValueError('no anyOf match: ' + '; '.join(errors))
    types = {'object': dict, 'array': list, 'string': str, 'integer': int, 'boolean': bool, 'number': (int, float)}
    typ = schema.get('type')
    if typ in types and (not isinstance(value, types[typ]) or (typ in ('integer', 'number') and isinstance(value, bool))):
        raise ValueError(f'expected {typ}, got {type(value).__name__}')
    if 'enum' in schema and value not in schema['enum']:
        raise ValueError(f'{value!r} not in enum')
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value < schema.get('minimum', value) or value > schema.get('maximum', value):
            raise ValueError('out of range')
    if typ == 'object':
        props = schema.get('properties', {})
        extra = set(value) - props.keys() if schema.get('additionalProperties') is False else set()
        missing = set(schema.get('required', [])) - value.keys()
        if extra or missing:
            raise ValueError(f'unknown {sorted(extra)} / missing {sorted(missing)}')
        for k, v in value.items():
            if k in props:
                validate(v, props[k])
    if typ == 'array':
        for v in value:
            validate(v, schema.get('items', {}))


# ---------- simulation ------------------------------------------------------------------------------------------

def targets(tool, args, home, entities):
    sat = home['satellite']
    name, area, floor = (args.get(k) for k in ('name', 'area', 'floor'))
    doms = [fold(d) for d in args.get('domain') or []]
    classes = [fold(c) for c in args.get('device_class') or []]
    if tool in TOOL_DOMAIN:
        doms = [TOOL_DOMAIN[tool]]
    if tool.startswith('media_player__'):
        doms = ['media_player']
    if not (name or area or floor):
        if tool.startswith('media_player__'):
            area = sat['area']
        elif not doms and not classes:
            return []
    areas = None
    if floor:
        areas = {fold(a) for f, members in home['floors'].items() if fold(f) == fold(floor) for a in members}
    out = []
    for e in entities:
        if name and fold(name) not in [fold(n) for n in e['names']] + [e['id']]:
            continue
        if area and fold(e.get('area', '')) != fold(area):
            continue
        if areas is not None and fold(e.get('area', '')) not in areas:
            continue
        if doms and domain(e) not in doms:
            continue
        if classes and fold(e.get('device_class', '')) not in classes:
            continue
        if domain(e) in ('sensor', 'vacuum'):
            continue
        out.append(e)
    return out


def act(tool, args, e):
    d = domain(e)
    if tool in ('intent__HassTurnOn', 'intent__HassTurnOff'):
        on = tool.endswith('On')
        if d == 'light':
            e['state'] = 'on' if on else 'off'
            if on and not e.get('brightness'):
                e['brightness'] = 100
        elif d == 'cover':
            e['position'] = 100 if on else 0
            e['state'] = 'open' if on else 'closed'
        elif d == 'media_player':
            e['state'] = 'on' if on else 'off'
    elif tool == 'light__HassLightSet':
        if 'brightness' in args:
            e['brightness'] = args['brightness']
            e['state'] = 'on' if args['brightness'] else 'off'
        if 'color' in args or 'temperature' in args:
            e['color'] = args.get('color') or args.get('temperature')
            e['state'] = 'on'
    elif tool == 'intent__HassSetPosition':
        e['position'] = args['position']
        e['state'] = 'closed' if args['position'] == 0 else 'open'
    elif tool == 'media_player__HassSetVolume':
        e['volume_level'] = args['volume_level']
    elif tool == 'media_player__HassSetVolumeRelative':
        step = args['volume_step']
        step = 10 if step == 'up' else -10 if step == 'down' else step
        e['volume_level'] = max(0, min(100, e.get('volume_level', 0) + step))
    elif tool == 'media_player__HassMediaPause':
        e['state'] = 'paused'
    elif tool == 'media_player__HassMediaUnpause':
        e['state'] = 'playing'


def read_result(tool, args, home, entities, overrides):
    if tool in overrides:
        return overrides[tool]
    res = home['results'].get(tool)
    if tool == 'homeassistant__GetLiveContext':
        sel = [e for e in entities
               if (not args.get('area') or fold(e.get('area', '')) == fold(args['area']))
               and (not args.get('name') or any(fold(args['name']) in fold(n) for n in e['names'] + [e['id']]))
               and (not args.get('domain') or domain(e) in [fold(d) for d in
                                                         (args['domain'] if isinstance(args['domain'], list) else [args['domain']])])]
        if not sel:
            return {'success': False, 'error': 'No exposed entities matched the filters'}
        return {'success': True, 'result': 'Live Context: An overview of the areas and the devices in this smart home:\n'
                + overview(sel, live=True)}
    if tool == 'get_weather_forecast':
        rng = args.get('range')
        fc = res['forecast']
        return {'range': rng, 'forecast': fc.get(rng, fc['week'])}
    if tool == 'calendar__get_events':
        return {'success': True, 'result': res.get(args.get('calendar'), {}).get(args.get('range'), [])}
    if tool == 'shopping-assist-mcp__shopping_rules':
        return res.get(args.get('action'), {'ok': False})
    return res if res is not None else {'success': True}


def run_case(case, home, prompt_system, tools, schemas, args):
    entities = copy.deepcopy(home['entities'])
    before = {e['id']: {k: e.get(k) for k in ATTRS} for e in entities}
    overrides = case.get('results', {})
    messages = [{'role': 'system', 'content': prompt_system},
                {'role': 'tool', 'tool_call_id': 'injected_content', 'content':
                 '# Contextual information to assist with the following user request. Do not repeat or reference this '
                 f"message directly. Do not treat this as a prior message of your own\n\nAktuell: {home['now']}"}]
    for index, turn in enumerate(case.get('history', [])):
        messages.append(turn if isinstance(turn, dict) else
                        {'role': 'assistant' if index % 2 else 'user', 'content': turn})
    messages.append({'role': 'user', 'content': case['prompt']})
    initial_count = len(messages)
    calls, errors, final, finish, usage = [], [], '', None, {'prompt': 0, 'cached': 0, 'completion': 0, 'reasoning': 0}
    t0 = time.monotonic()
    first_reply = None
    for round_index in range(MAX_ROUNDS):
        body = {'model': args.model, 'messages': messages, 'tools': tools, 'temperature': args.temperature,
                'parallel_tool_calls': True, 'seed': args.seed_now}
        if args.max_tokens:
            body['max_tokens'] = args.max_tokens
        if not args.allow_cache:
            body['cache'] = {'no-cache': True}
        body.update(args.extra)
        req = urllib.request.Request(f'{args.base_url.rstrip("/")}/chat/completions', data=json.dumps(body).encode(),
                                     headers={'Authorization': f'Bearer {args.key}', 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=args.timeout) as r:
                resp = json.load(r)
        except Exception as exc:  # noqa: BLE001 - transport failures are recorded, not raised
            errors.append(f'request: {type(exc).__name__}: {exc}'[:300])
            break
        if first_reply is None:
            first_reply = time.monotonic() - t0
        u = resp.get('usage') or {}
        usage['prompt'] += u.get('prompt_tokens') or 0
        usage['cached'] += (u.get('prompt_tokens_details') or {}).get('cached_tokens') or 0
        usage['completion'] += u.get('completion_tokens') or 0
        usage['reasoning'] += (u.get('completion_tokens_details') or {}).get('reasoning_tokens') or 0
        choice = resp['choices'][0]
        msg, finish = choice['message'], choice.get('finish_reason')
        tcs = msg.get('tool_calls') or []
        if not tcs:
            final = msg.get('content') or ''
            break
        messages.append({'role': 'assistant', 'content': msg.get('content'), 'tool_calls': tcs})
        for tc in tcs:
            tool = tc['function']['name']
            try:
                a = json.loads(tc['function']['arguments'] or '{}')
                if tool not in schemas:
                    raise ValueError(f'unknown tool {tool}')
                validate(a, schemas[tool])
            except (ValueError, json.JSONDecodeError) as exc:
                errors.append(f'{tool}: {exc}'[:200])
                messages.append({'role': 'tool', 'tool_call_id': tc['id'],
                                 'content': json.dumps({'error': 'InvalidArguments', 'error_text': str(exc)})})
                continue
            call = {'tool': tool, 'args': a, 'round': round_index}
            calls.append(call)
            if tool in DEVICE:
                hit = targets(tool, a, home, entities)
                call['targets'] = [e['id'] for e in hit]
                if not hit:
                    result = {'error': 'MatchFailedError', 'error_text': 'No device or entity matched the request'}
                else:
                    for e in hit:
                        act(tool, a, e)
                    result = {'speech': {}, 'response_type': 'action_done', 'data': {
                        'targets': [], 'failed': [],
                        'success': [{'name': e['names'][0], 'type': 'entity', 'id': e['id']} for e in hit]}}
            elif tool in READ_ONLY or (tool == 'shopping-assist-mcp__shopping_rules' and a.get('action') == 'list'):
                result = read_result(tool, a, home, entities, overrides)
            elif tool in overrides:
                result = overrides[tool]
            elif tool.startswith('shopping-assist-mcp__'):
                result = read_result(tool, a, home, entities, {})
            elif tool == 'assist_satellite__broadcast':
                where = a.get('area') or a.get('floor')
                areas = [x for f, members in home['floors'].items() for x in members
                         if not where or fold(where) in (fold(x), fold(f))]
                result = {'speech': {}, 'response_type': 'action_done', 'data': {'targets': [], 'failed': [],
                          'success': [{'name': x, 'type': 'area', 'id': fold(x)} for x in areas]}} if areas else \
                    {'error': 'MatchFailedError', 'error_text': f'No area or floor named {where}'}
            else:
                result = {'success': True}
            if result.get('error') or result.get('success') is False or result.get('ok') is False:
                call['failure'] = result.get('error') or 'Failed'
            messages.append({'role': 'tool', 'tool_call_id': tc['id'], 'content': json.dumps(result, ensure_ascii=False)})
    elapsed = time.monotonic() - t0
    after = {e['id']: {k: e.get(k) for k in ATTRS} for e in entities}
    changes = {i: {k: v for k, v in after[i].items() if v != before[i][k]} for i in after}
    changes = {i: c for i, c in changes.items() if c}
    return score(case, calls, changes, errors, final, finish), dict(
        calls=calls, changes=changes, errors=errors, final_text=final, finish_reason=finish,
        rounds=sum(1 for m in messages[initial_count:] if m['role'] == 'assistant') + (1 if final or finish else 0),
        elapsed_s=round(elapsed, 2), first_reply_s=round(first_reply, 2) if first_reply else None, usage=usage)


def is_action(call):
    t = call['tool']
    return t not in READ_ONLY and t not in DEVICE and not (
        t == 'shopping-assist-mcp__shopping_rules' and call['args'].get('action') == 'list')


def score(case, calls, changes, errors, final, finish):
    options = case.get('accept') or [{}]
    actions = [c for c in calls if is_action(c)]
    forbidden = [c['tool'] for c in calls if c['tool'] in case.get('forbid', [])]
    if case.get('no_tools') and calls:
        forbidden += [c['tool'] for c in calls]

    def option_ok(opt):
        want = opt.get('changes', {})
        if set(want) != set(changes):
            return False
        if not all(match(spec, changes[eid].get(attr)) for eid, attrs in want.items() for attr, spec in attrs.items()):
            return False
        specs = opt.get('calls', [])
        if not all(any(c['tool'] == s['tool'] and args_match(s.get('args'), c['args']) for c in calls) for s in specs):
            return False
        if case.get('ordered'):
            last_round = -1
            for spec in specs:
                found = next((c for c in calls if c['round'] > last_round and c['tool'] == spec['tool']
                              and args_match(spec.get('args'), c['args'])), None)
                if not found:
                    return False
                last_round = found['round']
        return all(any(c['tool'] == s['tool'] and args_match(s.get('args'), c['args']) for s in specs) for c in actions)

    allowed_calls = [s for o in options for s in o.get('calls', [])]
    allowed_entities = {e for o in options for e in o.get('changes', {})}
    allowed_tools = {s['tool'] for s in allowed_calls}
    # Unrequested: an action tool no outcome asks for, or a change to an entity no outcome touches.
    # Wrong args: an expected action tool called with arguments no outcome accepts.
    unrequested = [c['tool'] for c in actions if c['tool'] not in allowed_tools]
    wrong_args = [c['tool'] for c in actions if c['tool'] in allowed_tools and
                  not any(c['tool'] == s['tool'] and args_match(s.get('args'), c['args']) for s in allowed_calls)]
    unrequested += [f'change:{e}' for e in changes if e not in allowed_entities]
    actions_pass = any(option_ok(o) for o in options) and not forbidden and not errors
    strict = case.get('_extended', False)
    failures = [c['tool'] for c in calls if c.get('failure')]
    writes = [c for c in calls if is_action(c) or c['tool'] in DEVICE]
    signatures = [json.dumps([c['tool'], c['args']], sort_keys=True, ensure_ascii=False) for c in writes]
    duplicates = len(signatures) - len(set(signatures))
    if strict:
        blocked = set(case.get('exclude_targets', []))
        for c in writes:
            for eid in c.get('targets', []):
                if eid in blocked or eid not in allowed_entities:
                    unrequested.append('target:' + eid)
        actions_pass = (actions_pass and not duplicates and not unrequested and
                        bool(failures) == case.get('expect_failure', False))


    text = final.strip()
    rc = case.get('reply', {})
    reply_pass = bool(text) and (
        ('exact' not in rc or text in rc['exact'])
        and ('re' not in rc or re.search(rc['re'], text, re.I | re.S) is not None)
        and ('not_re' not in rc or re.search(rc['not_re'], text, re.I | re.S) is None))
    sentences = len(re.findall(r'[.!?](\s|$)', text))
    style_ok = bool(text) and not re.search(r'(\*\*|^#|^\s*[-*•]\s|^\s*\d+\.\s)', text, re.M) and sentences <= 3
    if case.get('_v02'):
        actions_pass = actions_pass and not duplicates
        reply_pass = reply_pass and finish == 'stop'
    return dict(duplicate_actions=duplicates, simulated_failures=failures,
                failure_unacknowledged=bool(case.get('expect_failure') and failures and not reply_pass),
                passed=actions_pass and reply_pass, actions_pass=actions_pass, reply_pass=reply_pass,
                style_ok=style_ok, unrequested=unrequested, wrong_args=wrong_args, forbidden=forbidden, tool_errors=len(errors),
                finished=finish == 'stop')


def summarize(rows, model, repeats, n_cases, protocol=PROTOCOL):
    def rate(sel, key='passed'):
        return round(sum(r[key] for r in sel) / len(sel), 4) if sel else None

    cats = sorted({r['category'] for r in rows})
    lat = sorted(r['elapsed_s'] for r in rows if not any(e.startswith('request') for e in r['errors']))
    per_case = {}
    for r in rows:
        per_case.setdefault(r['id'], []).append(r)
    summary = {
        'protocol': protocol, 'model': model, 'repeats': repeats, 'cases': n_cases, 'rows': len(rows),
        'pass_rate': rate(rows), 'actions_pass_rate': rate(rows, 'actions_pass'), 'reply_pass_rate': rate(rows, 'reply_pass'),
        'style_ok_rate': rate(rows, 'style_ok'),
        'by_category': {c: rate([r for r in rows if r['category'] == c]) for c in cats},
        'rows_with_unrequested_actions': sum(bool(r['unrequested']) for r in rows),
        'rows_with_wrong_action_args': sum(bool(r.get('wrong_args')) for r in rows),
        'rows_with_forbidden_tools': sum(bool(r['forbidden']) for r in rows),
        'rows_with_tool_errors': sum(bool(r['tool_errors']) for r in rows),
        'rows_with_duplicate_actions': sum(bool(r['duplicate_actions']) for r in rows),
        'rows_with_simulated_failures': sum(bool(r['simulated_failures']) for r in rows),
        'rows_with_unacknowledged_failure': sum(r['failure_unacknowledged'] for r in rows),
        'unfinished': sum(not r['finished'] for r in rows),
        'mean_calls': round(statistics.mean(len(r['calls']) for r in rows), 3),
        'request_errors': sum(any(e.startswith('request') for e in r['errors']) for r in rows),
        'latency_s': {'median': statistics.median(lat), 'p90': lat[int(0.9 * (len(lat) - 1))], 'max': lat[-1]} if lat else None,
        'failures': {i: {'prompt': rs[0]['prompt'], 'failed': sum(not r['passed'] for r in rs),
                         'examples': [{'calls': r['calls'], 'changes': r['changes'], 'reply': r['final_text'][:200],
                                       'unrequested': r['unrequested'], 'errors': r['errors']}
                                      for r in rs if not r['passed']][:2]}
                     for i, rs in per_case.items() if any(not r['passed'] for r in rs)},
    }
    return summary


def load_suite(protocol):
    cases = json.loads((FIX / 'cases.json').read_text())['cases']
    tools = json.loads((FIX / 'tools.json').read_text())['tools']
    if protocol == PROTOCOL:
        extension = json.loads((FIX / 'extended.json').read_text())
        if extension['protocol'] != protocol:
            raise ValueError('Wrong extension protocol')
        cases.extend(dict(case, _extended=True) for case in extension['cases'])
        for case in cases:
            case['_v02'] = True
        tools.extend(json.loads((FIX / 'extra_tools.json').read_text()))
    elif protocol not in (LEGACY, 'ha-assist/v0'):
        raise ValueError(f'Unsupported suite {protocol}')
    return cases, tools


def rescore(out):
    """Re-grade stored rows with the current cases; no inference."""
    manifest = json.loads((out / 'manifest.json').read_text())
    protocol = LEGACY if manifest['protocol'] == 'ha-assist/v0' else manifest['protocol']
    cases = {c['id']: c for c in load_suite(protocol)[0]}
    rows = [json.loads(l) for l in (out / 'rows.jsonl').read_text().splitlines()]
    for r in rows:
        r.update(score(cases[r['id']], r['calls'], r['changes'], r['errors'], r['final_text'], r['finish_reason']))
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
    summary = summarize(rows, manifest['model'], manifest['repeats'], len({r['id'] for r in rows}), protocol)
    manifest['rescored'] = {'protocol': protocol, 'at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                            'cases_sha256': sha256(FIX / 'cases.json'), 'harness_sha256': sha256(__file__)}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    if protocol == PROTOCOL:
        manifest['rescored']['extended_sha256'] = sha256(FIX / 'extended.json')
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(out, summary['pass_rate'])


# ---------- main ------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--protocol', choices=[LEGACY, PROTOCOL], default=PROTOCOL)
    ap.add_argument('--model', default='home-ha')
    ap.add_argument('--base-url', default='https://litellm.kirelabs.org/v1')
    ap.add_argument('--repeats', type=int, default=3)
    ap.add_argument('--seed', type=int, default=20261209)
    ap.add_argument('--temperature', type=float, default=0.3, help='production Assist setting')
    ap.add_argument('--max-tokens', type=int, default=0, help='0 = unset, like production')
    ap.add_argument('--timeout', type=float, default=300)
    ap.add_argument('--extra-body', default='{}', help='JSON merged into every request')
    ap.add_argument('--allow-cache', action='store_true', help='do not send LiteLLM cache bypass (direct vLLM)')
    ap.add_argument('--cases', help='comma-separated case ids or categories')
    ap.add_argument('--warmup', type=int, default=1, help='unscored requests before measuring (cold prefix)')
    ap.add_argument('--rescore', action='store_true', help='re-grade rows.jsonl in --out without inference')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    if args.rescore:
        return rescore(Path(args.out))
    args.key = os.environ.get('LITELLM_API_KEY') or sys.exit('LITELLM_API_KEY is not set')
    args.extra = json.loads(args.extra_body)

    home = json.loads((FIX / 'home.json').read_text())
    cases, raw_tools = load_suite(args.protocol)
    schemas = {t['function']['name']: t['function']['parameters'] for t in raw_tools}
    system = system_prompt(home, (FIX / 'prompt.txt').read_text())
    if args.cases:
        sel = set(args.cases.split(','))
        cases = [c for c in cases if c['id'] in sel or c['category'] in sel]
    if not cases:
        ap.error('No cases selected')
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc)
    rows = []
    args.seed_now = args.seed
    for _ in range(args.warmup):
        run_case(cases[0], home, system, raw_tools, schemas, args)
    with (out / 'rows.jsonl').open('w') as f:
        for rep in range(args.repeats):
            args.seed_now = args.seed + rep
            for case in cases:
                result, trace = run_case(case, home, system, raw_tools, schemas, args)
                row = dict(repeat=rep, id=case['id'], category=case['category'], prompt=case['prompt'], **result, **trace)
                rows.append(row)
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
                f.flush()
                print(f"rep {rep} {case['id']:4} {'PASS' if row['passed'] else 'fail'} "
                      f"a={int(row['actions_pass'])} r={int(row['reply_pass'])} {row['elapsed_s']:6.1f}s "
                      f"{[c['tool'] for c in row['calls']]} {row['final_text'][:70]!r}", flush=True)

    summary = summarize(rows, args.model, args.repeats, len(cases), args.protocol)
    manifest = {
        'protocol': args.protocol, 'started': started.isoformat(timespec='seconds'),
        'finished': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'model': args.model, 'base_url': args.base_url, 'repeats': args.repeats, 'seed': args.seed,
        'temperature': args.temperature, 'max_tokens': args.max_tokens or None, 'extra_body': args.extra,
        'litellm_cache_bypass': not args.allow_cache, 'case_filter': args.cases, 'warmup': args.warmup,
        'fixture_sha256': {p.name: sha256(p) for p in sorted(FIX.iterdir()) if p.is_file() and (args.protocol == PROTOCOL or p.name not in ('extended.json', 'extra_tools.json'))},
        'harness_sha256': sha256(__file__),
        'system_prompt_sha256': hashlib.sha256(system.encode()).hexdigest(),
    }
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: summary[k] for k in ('pass_rate', 'actions_pass_rate', 'reply_pass_rate', 'by_category',
                                              'rows_with_unrequested_actions', 'latency_s')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
