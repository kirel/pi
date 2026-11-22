import pathlib,subprocess,time,json
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108')
start=time.monotonic()
for logfile,marker in [('base-fetch.log','BASE_WEIGHTS_READY'),('fast-fetch.log','FAST_VARIANT_READY')]:
 while marker not in (R/logfile).read_text():
  if time.monotonic()-start>3600:raise TimeoutError('Pinned checkpoint download did not finish')
  time.sleep(10)
cmd=['docker','run','--rm','--name','hyperqwen-bench-prepare','--memory','12g','--cpus','2','-e','HF_HUB_OFFLINE=1','-e','HF_HOME=/cache/huggingface','-e','DFLASH2=0','-e','FAST_VARIANT=1','-e','OMP_NUM_THREADS=2','-v',str(R/'models')+':/app/models','-v',str(R/'cache')+':/cache','local/hyperqwen-bench-pthfa:6ab9bd0','prepare']
with (R/'canonical-prepare.log').open('w') as out:subprocess.run(cmd,check=True,stdout=out,stderr=out,timeout=1800)
p=R/'models/Qwen3.8-27B-W4A16-AutoRound-fast';m={'time':time.time(),'model_dir':str(p),'config':json.loads((p/'config.json').read_text())};(R/'canonical-ready.json').write_text(json.dumps(m,indent=2));print('CANONICAL_PREPARED',flush=True)
