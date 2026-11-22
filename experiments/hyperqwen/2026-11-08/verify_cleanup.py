"""Read only counts for this benchmark's two aliases and key label."""
import subprocess,json,pathlib,time
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108')
p=json.loads(subprocess.check_output(['docker','inspect','litellm-postgres']))[0];e=dict(x.split('=',1) for x in p['Config']['Env'])
q='''SELECT json_build_object('benchmark_models_remaining',(SELECT count(*) FROM "LiteLLM_ProxyModelTable" WHERE model_name IN ('hqbench-20261108-think','hqbench-20261108-nothink')),'benchmark_keys_remaining',(SELECT count(*) FROM "LiteLLM_VerificationToken" WHERE key_alias='hyperqwen-benchmark-20261108'));'''
r=subprocess.run(['docker','exec','-i','litellm-postgres','psql','-U',e['POSTGRES_USER'],'-d',e['POSTGRES_DB'],'-At'],input=q,text=True,capture_output=True)
assert r.returncode==0,'Scoped cleanup-count query failed'
d=json.loads(r.stdout.strip());d['time']=time.time();(R/'cleanup-verification.json').write_text(json.dumps(d,indent=2));print(json.dumps(d));assert d['benchmark_models_remaining']==d['benchmark_keys_remaining']==0
