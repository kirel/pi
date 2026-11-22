#!/usr/bin/env python3
"""Same corpus, seeds and native cache checks in each boot arm; no tuning changes."""
import argparse, csv, hashlib, json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'strata'))
import benchmark_update as old

HOST = 'daniel@192.168.50.10'
old.BASE = 'http://192.168.50.10:9292/upstream/' + old.MODEL
CORPUS = Path(__file__).resolve().parents[2] / 'strata/reasoning-results-2026-10-06/prefill-corpus.json'
QUERY = 'index,temperature.gpu,utilization.gpu,clocks.current.sm,clocks.current.memory,power.draw,power.limit,clocks_event_reasons.sw_thermal_slowdown'

def ssh(*args):
    return subprocess.check_output(['ssh', '-o', 'ConnectTimeout=10', HOST, *args], text=True)

def cards():
    rows = ssh('nvidia-smi -i 0,1 --query-gpu=' + QUERY + ' --format=csv,noheader,nounits')
    return [dict(zip(QUERY.split(','), [v.strip() for v in row])) for row in csv.reader(rows.splitlines())]

def main():
    p = argparse.ArgumentParser(); p.add_argument('arm'); p.add_argument('--reps',type=int,default=3)
    p.add_argument('--out',type=Path,default=Path(__file__).parent/'results')
    a = p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    corpus=json.loads(CORPUS.read_text()); cases={n:[c for c in corpus if c['length']==n] for n in (4096,65536)}
    assert all(len(v)>=a.reps for v in cases.values())
    status=old.fetch('/v1/status'); assert status['engine']=='0.1.47' and status['activity']['in_flight']==0
    ssh('docker restart '+old.MODEL)
    deadline=time.monotonic()+300
    while True:
        try:
            status=old.fetch('/v1/status')
            if status['loaded'] and status['activity']['in_flight']==0:break
        except Exception:pass
        if time.monotonic()>deadline:raise RuntimeError('Backend restart timeout')
        time.sleep(3)
    log=ssh('docker exec '+old.MODEL+' cat /tmp/strata-engine.log').rsplit('[strata]',1)[-1]
    assert '--prefill 8192' in log and '--expert-cache 4600' in log and '--layer-split 24' in log
    assert 'expert cache 6885 slots' in log and 'expert cache 5246 slots' in log, 'Cache placement differs; do not compare this arm'
    assert 'prefill plan:' not in log, 'Unexpected automatic prefill planning'
    (a.out/(a.arm+'-startup.log')).write_text(log)
    meta={'arm':a.arm,'boot_id':ssh('cat /proc/sys/kernel/random/boot_id').strip(),
          'cmdline':ssh('cat /proc/cmdline').strip(),'corpus_sha256':hashlib.sha256(CORPUS.read_bytes()).hexdigest(),
          'engine':status['engine'],'reps':a.reps,'decode_tokens':1024,'cool_below_c':50,
          'method':'Fresh backend; 4K and 64K warmups followed by paired 4K/64K cases; reverse length order on odd reps; no OS cache flush'}
    (a.out/(a.arm+'-method.json')).write_text(json.dumps(meta,indent=2))
    with (a.out/(a.arm+'-strata.jsonl')).open('x') as out:
        for kind,rep,n in [('warmup',0,4096),('warmup',0,65536)]+[('sample',rep,n) for rep in range(a.reps) for n in ((4096,65536) if rep%2==0 else (65536,4096))]:
            deadline=time.monotonic()+900
            while True:
                g=cards()
                assert all(float(c['power.limit'])==250 for c in g),g
                if max(float(c['temperature.gpu']) for c in g)<=50:break
                if time.monotonic()>deadline:raise RuntimeError('Cooling timeout')
                time.sleep(5)
            assert old.fetch('/v1/status')['activity']['in_flight']==0
            before=old.fetch('/metrics')
            case={**cases[n][rep], 'seed':202610280000+n+rep+(1000000 if kind=='warmup' else 0)}
            log=a.out/f'{a.arm}-{kind}-{n}-{rep}-gpu.csv'
            with log.open('w') as telemetry:
                monitor=subprocess.Popen(['ssh',HOST,'nvidia-smi -i 0,1 --query-gpu=timestamp,'+QUERY+' --format=csv,noheader,nounits -l 1'],stdout=telemetry)
                try:
                    result=old.speed.generate(old.BASE,old.MODEL,case,1024,'low')
                    native=old.validate(before,old.fetch('/metrics'),result,False)
                finally:
                    monitor.terminate(); monitor.wait(timeout=15)
            row=dict(arm=a.arm,kind=kind,rep=rep,length=n,result=result,native=native,gpu_before=g,gpu_after=cards())
            out.write(json.dumps(row,ensure_ascii=False)+'\n');out.flush()
            print(json.dumps({k:row[k] for k in ('arm','kind','rep','length')} | {'prefill_tok_s':native['prompt_tokens']/(native['prompt_ms']/1000),'decode_tok_s':native['decode_tok_s']}),flush=True)

if __name__=='__main__':main()
