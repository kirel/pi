#!/usr/bin/env python3
"""Run on a consumer host; emit only sanitized model/HTTP evidence, never keys."""
import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.request

GEMINI = ['gemini-4-carbon-high', 'gemini-4-argon-high']
CLAUDE = ['claude-fable-5-2', 'claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-opus-5-5']
BASE = 'https://litellm-remote.kirelabs.org'


def request(key, path, body=None):
    req = urllib.request.Request(BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        # Do not expose raw error messages: LiteLLM can include credentials in them.
        return error.code, {}
    except Exception as error:
        return type(error).__name__, {}


def check(alias, key, excluded=False):
    status, catalog = request(key, '/v1/models')
    ids = [m['id'] for m in catalog.get('data', [])]
    results = []
    for model in GEMINI + (CLAUDE if excluded else []):
        status, body = request(key, '/v1/chat/completions', {'model': model,
            'messages': [{'role': 'user', 'content': 'Reply exactly OK'}],
            'max_tokens': 32, 'stream': False})
        content = body.get('choices', [{}])[0].get('message', {}).get('content')
        results.append({'requested': model, 'http': status, 'returned': body.get('model'),
                        'expected_OK': content == 'OK'})
    return {'client': alias, 'visible': [m for m in GEMINI + CLAUDE if m in ids], 'tests': results}


def main():
    mode = sys.argv[1]
    clients = []
    if mode in ('family', 'local'):
        names = ['hermes-' + n for n in ('multipurpose', 'anna', 'marian', 'nele', 'sabine')] if mode == 'family' else ['hermes-local']
        for name in names:
            data = json.loads(subprocess.check_output(['docker', 'inspect', name]))[0]
            env = dict(e.split('=', 1) for e in data['Config']['Env'] if '=' in e)
            clients.append((name, env['LITELLM_API_KEY'], mode == 'family'))
    elif mode == 'pi':
        key = subprocess.check_output(['/usr/local/bin/op-sa', 'read',
            'op://homelab/Pi Remote LiteLLM/credential'], stderr=subprocess.PIPE).decode().strip()
        clients.append(('pi-remote', key, False))
    else:
        raise ValueError('Unknown consumer class')
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda c: check(*c), clients))
    print(json.dumps(results, indent=2))
    assert all(t['http'] == 403 for c in results for t in c['tests'] if t['requested'] in CLAUDE), 'Claude boundary failed'
    assert all(t['http'] == 200 and t['expected_OK'] for c in results for t in c['tests'] if t['requested'] == GEMINI[1]), 'Argon inference failed'


if __name__ == '__main__':
    main()
