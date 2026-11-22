"""Copy only allowlisted nonsecret experiment artifacts; never inspect backups or key state."""
import io,pathlib,subprocess,tarfile
R=pathlib.Path(__file__).resolve().parent
remote=r'''
import pathlib,tarfile,sys
r=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108')
names=set()
for pattern in ['corpus-*.json','*-raw.jsonl','*-telemetry.json','candidate-*-launch.json','candidate-*-schema-smoke.json','candidate-*-vision-smoke.json','baseline-vision-smoke.json','candidate-*-runtime.log','*-phase-error.json']:
 names.update(p.name for p in r.glob(pattern))
names.update(['tokenizer-comparison.json','restored-kv-evidence.json','lifecycle-completion.json','cleanup-verification.json','STATE','hardware-evidence.txt','candidate-packages.json','baseline-manifest.json','candidate-manifest.json','base-model-manifest.json','fast-model-manifest.json','drafter-manifest.json','usage-aggregate.json','hermes-code-verification.json','agent-harness-baseline.py','agent-harness-sha256.txt','quality-summary.json','variant-decisions.json','restore-verification.json','intermediate-restore-verification.json','intermediate-normal-route.json','final-verification.json','normal-route-verification.json','proxy-metadata.jsonl','production-summary.json','canonical-ready.json','candidate-verify.log','canonical-verify.log','canonical-prepare.log','after-unload-gpu.txt'])
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as t:
 for n in sorted(names):
  p=r/n
  if p.is_file() and not any(v in n for v in ['private','secret']):t.add(p,arcname=n)
 for directory in ['agent/source','agent/artifacts']:
  for p in (r/directory).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:t.add(p,arcname=str(p.relative_to(r)))
 for p in (r/'agent').glob('*-agent-raw.jsonl'):t.add(p,arcname=str(p.relative_to(r)))
'''
p=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','daniel@192.168.50.10','python3','-'],input=remote.encode(),capture_output=True,check=True)
with tarfile.open(fileobj=io.BytesIO(p.stdout),mode='r:gz') as t:
 for member in t.getmembers():
  target=(R/member.name).resolve()
  if not member.isfile() or R not in target.parents:raise ValueError('Unsafe archive member')
  target.parent.mkdir(parents=True,exist_ok=True)
  target.write_bytes(t.extractfile(member).read())
  target.chmod(0o600)
print('COLLECTED_SAFE_ARTIFACTS',len(p.stdout),'compressed bytes')
