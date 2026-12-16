"""Run on AI Lab: consume existing Pi credentials via op-sa, print metadata only."""
import json
import subprocess
import sys
import urllib.error
import urllib.request

site = sys.argv[1]
assert site in ('local', 'remote')
base = 'https://litellm' + ('-remote' if site == 'remote' else '') + '.kirelabs.org'


def op(*args):
    return subprocess.run(['/usr/local/bin/op-sa', *args], capture_output=True, check=True).stdout


try:
    items = json.loads(op('item', 'list', '--vault', 'homelab', '--format', 'json'))
    matches = [x for x in items if x['title'].lower().startswith('pi ')
               and 'litellm' in x['title'].lower()
               and ('remote' in x['title'].lower()) == (site == 'remote')]
    assert len(matches) == 1
    key = op('item', 'get', matches[0]['id'], '--vault', 'homelab',
             '--fields', 'credential', '--reveal').decode().strip()
    headers = {'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'}
    req = urllib.request.Request(base + '/v1/models', headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        models = [m['id'] for m in json.load(response)['data']]
    model = 'home' if site == 'local' else 'gpt-6.2-sol-cpa'
    assert model in models
    for path in ['/health/readiness', '/ui/']:
        with urllib.request.urlopen(base + path, timeout=20) as r:
            assert r.status == 200
    if site == 'local':
        with urllib.request.urlopen('http://ailab-ubuntu.lan:9292/running', timeout=10) as r:
            assert any(m['model'] == 'Qwen4-35B-A3B-QEngine' and m['state'] == 'ready'
                       for m in json.load(r)['running']), 'refuse_model_switch'
    tests = [('/v1/responses', {'input': 'Reply OK.', 'instructions': 'Reply briefly.',
                              'max_output_tokens': 128, 'store': False})]
    if site == 'local':
        tests.insert(0, ('/v1/chat/completions', {'messages': [{'role': 'user', 'content': 'Reply OK.'}],
                                                'max_tokens': 128, 'store': False}))
    for path, body in tests:
        body.update(model=model, stream=True, disable_fallbacks=True)
        req = urllib.request.Request(base + path, json.dumps(body).encode(), headers)
        text = completed = done = False
        finish = []
        with urllib.request.urlopen(req, timeout=90) as r:
            assert r.status == 200
            for line in r:
                line = line.decode().strip()
                if line == 'data: [DONE]':
                    done = True
                elif line.startswith('data: '):
                    event = json.loads(line[6:])
                    assert 'error' not in event and event.get('type') != 'response.failed'
                    text |= event.get('type') == 'response.output_text.delta' and bool(event.get('delta'))
                    if event.get('type') == 'response.completed':
                        assert event['response']['status'] == 'completed'
                        completed = True
                    for choice in event.get('choices', []):
                        text |= bool(choice.get('delta', {}).get('content'))
                        if choice.get('finish_reason'):
                            finish.append(choice['finish_reason'])
        assert text and (completed if path.endswith('responses') else done and 'stop' in finish)
        print(json.dumps({'site': site, 'path': path, 'status': 200, 'text': text,
                          'completed': completed, 'done': done, 'finish': finish,
                          'fallbacks': False}), flush=True)
    print(json.dumps({'site': site, 'models': len(models), 'ui': 200, 'readiness': 200, 'passed': True}))
except Exception as error:
    print(json.dumps({'site': site, 'passed': False, 'error_type': type(error).__name__,
                      'status': getattr(error, 'code', None)}))
    sys.exit(1)
