#!/usr/bin/env python3
"""Direct exact-ID CPA checks; credentials remain in this process."""
import json
from pathlib import Path
import subprocess
import urllib.error
import urllib.request
import yaml
r = Path('/opt/litellm-remote')
c = yaml.safe_load((r / 'cpa-config.yaml').read_text())
d = json.loads(subprocess.check_output(['docker', 'inspect', 'litellm-remote-cpa-1']))[0]
base = 'http://' + next(iter(d['NetworkSettings']['Networks'].values()))['IPAddress'] + ':8317'
headers = {'Authorization': 'Bearer ' + c['api-keys'][0], 'Content-Type': 'application/json'}
with urllib.request.urlopen(urllib.request.Request(base + '/v1/models', headers=headers)) as z:
    catalog = {m['id']: m.get('owned_by') for m in json.load(z)['data']}
results = []
for model in ['claude-pro/claude-fable-5-2', 'claude-pro/claude-sonnet-5-5', 'claude-pro/claude-haiku-5-5', 'claude-pro/claude-opus-5-5']:
    req = urllib.request.Request(base + '/v1/chat/completions', headers=headers,
        data=json.dumps({'model': model, 'messages': [{'role': 'user', 'content': 'Reply exactly OK'}],
                         'max_tokens': 128, 'stream': False}).encode())
    try:
        with urllib.request.urlopen(req, timeout=90) as z:
            body = json.load(z)
            result = {'requested': model, 'http': z.status, 'returned': body.get('model'),
                      'expected_OK': body['choices'][0]['message']['content'] == 'OK'}
    except urllib.error.HTTPError as e:
        body = json.load(e)
        result = {'requested': model, 'http': e.code,
                  'model_not_found': body.get('error', {}).get('code') == 'model_not_found',
                  'unknown_provider': body.get('error', {}).get('message') == 'unknown provider for model ' + model}
    results.append({**result, 'catalog_owner': catalog.get(model)})
print(json.dumps(results, indent=2))
