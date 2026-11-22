import json
from pathlib import Path
import sys
sys.path.insert(0, '/home/daniel/code/pi/experiments/strata')
from probe_update import generate
model, output = sys.argv[1:]
url = 'http://192.168.50.10:9292/upstream/' + model
corpus = json.loads(Path('/home/daniel/code/pi/experiments/strata/reasoning-results-2026-10-06/prefill-corpus.json').read_text())
text = next(c['text'] for c in corpus if c['length'] == 4096 and c['rep'] == 0)
main = [{'role': 'system', 'content': 'Persistent synthetic cache probe 20261107.'}, {'role': 'user', 'content': text + '\nIgnore the records. What is 19 + 23? Answer only 42.'}]
aux = [{'role': 'system', 'content': 'Separate auxiliary cache probe 20261107.'}, {'role': 'user', 'content': 'What is 19 + 23? Answer only 42.'}]
rows = [generate(url, model, main), generate(url, model, aux), generate(url, model, main)]
cached = rows[-1]['usage'].get('prompt_tokens_details', {}).get('cached_tokens', 0)
result = dict(model=model, passed=cached >= 4096, cached_tokens=cached, rows=rows)
Path(output).write_text(json.dumps(result, indent=2) + '\n')
print(model, 'cached', cached, 'passed', result['passed'])
assert result['passed'], 'HA-like conversation prefix was not restored after auxiliary request'
