"""Finish this dated run: await candidate phase, verify restoration, repeat contaminated capacity cells."""
import pathlib,subprocess,time,json,sys
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108');deadline=time.monotonic()+7200
while pathlib.Path('/proc/3444578').exists():
 if time.monotonic()>deadline:raise SystemExit('Candidate phase wait timed out')
 time.sleep(10)
assert (R/'STATE').read_text().strip()=='FINISHED_long','Candidate phase did not finish normally; inspect recorded failure and restoration'
assert not (R/'restore-needed').exists() and not (R/'cleanup-needed').exists()
def run(*args,timeout=3600):subprocess.run([sys.executable,*map(str,args)],check=True,timeout=timeout)
run(R/'verify_restore.py')
(R/'STATE').write_text('PRODUCTION_RESTORED_CAPACITY_RECHECK\n')
run(R/'bench.py','--root',R,'--url','http://172.24.0.2:5801','--arm','baseline-capacity-clean','--lengths','245760','--sampling','greedy')
run(R/'vision_smoke.py','http://172.24.0.2:5801','baseline')
run(R/'quality_checks.py',R,'--execute')
run(R/'verify_restore.py')
(R/'STATE').write_text('MEASUREMENTS_COMPLETE_PRODUCTION_RESTORED\n');print('ALL_MEASUREMENTS_AND_RESTORATION_COMPLETE',flush=True)
