import importlib.util,json,time,urllib.request
from pathlib import Path
spec=importlib.util.spec_from_file_location('check','experiments/strata/benchmark_cache_01401.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.BASE='http://192.168.50.10:9292/upstream/'+m.MODEL
m.GPU_HOST='daniel@192.168.50.10'
out=Path('experiments/gpu-unlock/fixed-2026-10-28/results/final-checks')
out.mkdir(exist_ok=True)
with urllib.request.urlopen('https://strata.kirelabs.org/v1/status',timeout=240) as r: status=json.load(r)
assert status['engine']=='0.1.47',status
out.joinpath('status.json').write_text(json.dumps(status,indent=2))
row=m.generate([{'role':'user','content':'Wie viel ist 19 plus 23? Antworte nur mit der Zahl.'}])
assert row['math_pass'],row
out.joinpath('chat.json').write_text(json.dumps(row,indent=2))
print('Native Low-reasoning chat:',row['answer'],flush=True)
code=m.HA.replace("('19 plus 23', '20 plus 22', '21 plus 21', '84 geteilt durch 2', '40 plus 2')", "('19 plus 23',)")
code=code.replace('http://ailab-ubuntu.lan:9292','http://192.168.50.10:9292')
result=m.remote('root@192.168.50.5',['docker','exec','-i','litellm-proxy-container','python','-','gpu-unlock-restored-A2'],code)
out.joinpath('client-checks.jsonl').write_text(result)
for line in result.splitlines():
 row=json.loads(line);assert row['math_pass'] and row['backend_call_verified'] and row['engine']=='0.1.47',row
 print(row['agent'],row['answer'],row['engine'],flush=True)
