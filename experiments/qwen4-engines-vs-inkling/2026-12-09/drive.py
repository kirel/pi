#!/usr/bin/env python3
"""Run HA Assist + shopping sorter suites for one model across none/low/high via llama-swap."""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path('/home/daniel/code/pi')
OUT = Path(os.environ.get('DRIVE_OUT', ROOT / 'experiments/qwen4-engines-vs-inkling/2026-12-09'))
SWAP = 'http://ailab-ubuntu.lan:9292'
MODELS = {
    'inkling': 'Inkling-2-Mini-vLLM',
    'qengine': 'Qwen4-35B-A3B-QEngine',
    'rustingstrata': 'Qwen4-35B-A3B-RustingStrata',
}


def mode_body(arm, mode, for_shopping):
    if arm == 'inkling':
        return {'chat_template_kwargs': {'reasoning_effort': mode}}
    think = mode != 'none'
    body = {'chat_template_kwargs': {'enable_thinking': think, 'reasoning_effort': mode if think else 'off'}}
    # Qwen sampling as in the Qwen4 LiteLLM alias; HA keeps its own temperature 0.3.
    body.update({'top_p': 0.95, 'top_k': 20} if think else {'top_p': 0.8, 'presence_penalty': 1.5})
    if for_shopping:
        body['temperature'] = 1.0 if think else 0.7
    return body


def running():
    with urllib.request.urlopen(SWAP + '/running', timeout=20) as r:
        return [(m['model'], m['state']) for m in json.load(r)['running']]


def log(msg):
    line = f'{time.strftime("%H:%M:%S")} {msg}'
    print(line, flush=True)
    with (OUT / 'driver.log').open('a') as f:
        f.write(line + '\n')


def main():
    arm = sys.argv[1]
    modes = sys.argv[2].split(',') if len(sys.argv) > 2 else ['none', 'low', 'high']
    model = MODELS[arm]
    OUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, LITELLM_API_KEY='unused-llama-swap')
    for mode in modes:
        for suite in ('ha', 'shopping'):
            d = OUT / f'{arm}-{mode}' / suite
            if (d / 'summary.json').exists():
                log(f'{arm} {mode} {suite}: done, skipping')
                continue
            d.mkdir(parents=True, exist_ok=True)
            log(f'{arm} {mode} {suite}: start; running={running()}')
            if suite == 'ha':
                cmd = ['uv', 'run', 'python', 'scripts/benchmark_ha_assist.py', '--repeats', '3' if mode == 'none' else '2',
                       '--timeout', '600']
            else:
                cmd = ['uv', 'run', 'python', 'scripts/benchmark_shopping_sort.py', '--timeout', '900']
            cmd += ['--model', model, '--base-url', SWAP + '/v1', '--allow-cache',
                    '--extra-body', json.dumps(mode_body(arm, mode, suite == 'shopping')), '--out', str(d)]
            p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
            (d.parent / f'{suite}.log').write_text(p.stdout + p.stderr)
            tail = (p.stdout.strip().splitlines() or [''])[-1]
            log(f'{arm} {mode} {suite}: rc={p.returncode} {tail[:300]}; running={running()}')


if __name__ == '__main__':
    main()
