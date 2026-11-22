import json, pathlib, subprocess, sys, urllib.request, os, yaml
R=pathlib.Path('/home/daniel/inkling-bench-20261120'); P=pathlib.Path('/home/daniel/config/llama-swap/config.yaml'); N='Inkling-2-Mini-benchmark'
def write(b):
 with P.open('r+b') as f:f.write(b);f.truncate();f.flush();os.fsync(f.fileno())
if sys.argv[1]=='restore':
 assert P.read_bytes()==(R/'config.benchmark').read_bytes(), 'Concurrent config edit; preserve it'
 write((R/'config.before').read_bytes());print('RESTORED');raise SystemExit
with urllib.request.urlopen('http://172.24.0.2:5801/metrics',timeout=10) as f:
 lines=f.read().decode().splitlines()
 checks=[float(l.rsplit(' ',1)[1]) for l in lines if l.startswith(('vllm:num_requests_running{','vllm:num_requests_waiting{'))]
 assert checks and not any(checks),'Qwen busy'
old=P.read_bytes();c=yaml.safe_load(old);assert N not in c['models']
c['models'][N]={'cmd': 'docker run --rm --init --pull never --name inkling-bench-backend --gpus \'"device=0,1"\' --network container:llama-swap -v /home/daniel/inkling-bench-20261120:/bench:ro -w /bench/runtime -e LD_LIBRARY_PATH=/bench/runtime --entrypoint /bench/runtime/llama-server kirelabs/llama-swap:cuda-b12211-swap274 --model /bench/Inkling-2-Mini-UD-IQ4_XS.gguf --jinja --ctx-size 32768 --n-gpu-layers 99 --parallel 1 --temp 1 --top-p 1 --top-k 0 --min-p 0 --host 0.0.0.0 --port ${PORT}', 'cmdStop':'docker stop --timeout 15 inkling-bench-backend'}
c['groups']['3090']['members'].append(N)
new=yaml.safe_dump(c,sort_keys=False).encode();assert yaml.safe_load(new)==c
(R/'config.before').write_bytes(old);(R/'config.benchmark').write_bytes(new)
write(new);print('PROFILE_ADDED')
