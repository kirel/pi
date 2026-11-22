"""Host launcher. Benchmark-only key stays in a captured pipe, never argv or a file."""
import subprocess,json,pathlib,sys
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108');arm=sys.argv[1]
(R/'agent-state'/arm).mkdir(parents=True,exist_ok=True)
state=json.loads(subprocess.check_output(['docker','exec','litellm-proxy-container','cat','/tmp/hyperqwen-benchmark-routes.private.json']))
image=json.loads((R/'neighbors-before.private.json').read_text());image=next(x['Image'] for x in image if x['Name']=='/hermes-local')
cmd=['docker','run','--rm','-i','--name','hyperqwen-agent-'+arm,'--user','1000:1000','--network','container:llama-swap','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','3g','--cpus','2','-v',str(R/'agent')+':/bench','-v',str(R/'agent-state'/arm)+':/state','-e','HOME=/state','-e','BENCH_TASKS='+(sys.argv[2] if len(sys.argv)>2 else 'source,edit,retrieval'),'--entrypoint','/opt/hermes/.venv/bin/python',image,'/bench/agent_bench.py',arm,'https://litellm.kirelabs.org/v1','unused']
with (R/(arm+'-agent-progress.log')).open('a') as out:
 p=subprocess.run(cmd,input=json.dumps({'key':state['key']}),text=True,stdout=out,stderr=out,timeout=7200)
print('NATIVE_AGENT_SUITE_EXIT',arm,p.returncode,flush=True);sys.exit(p.returncode)
