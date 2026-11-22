"""Fresh private rollback snapshot and immutable candidate staging; no service change."""
import pathlib,subprocess,json,os,shutil,hashlib,time
R=pathlib.Path('/home/daniel/benchmarks/hyperqwen-migration-20261108');B=pathlib.Path('/home/daniel/benchmarks/hyperqwen-20261108');D=pathlib.Path('/home/daniel/config/llama-swap/hyperqwen');N='Qwen3.8-27B-Instruct-AutoRound-vLLM'
R.mkdir(mode=0o700,exist_ok=True);R.chmod(0o700)
# Resume only the private snapshot stage; never replace the original rollback state.
def save(n,d):p=R/n;p.write_text(json.dumps(d,indent=2));p.chmod(0o600)
prod=json.loads(subprocess.check_output(['docker','inspect',N]))[0];assert prod['State']['Running'] and prod['Image']=='sha256:bd8a5d7a8774800c92d714c0c226b32c1863f929150f36efd610aebcd12a335d'
image=json.loads(subprocess.check_output(['docker','image','inspect','local/hyperqwen-bench-full:6ab9bd0']))[0];assert image['Id']=='sha256:e0062715fd48ecee73c9155d9e9c0c5eabce0e257d4dce287b0f22de6023b76d'
if (R/'production-inspect.private.json').exists():
 old=json.loads((R/'production-inspect.private.json').read_text());assert prod['Id']==old['Id'] and prod['Config']['Cmd']==old['Config']['Cmd']
else:
 save('production-inspect.private.json',prod);save('neighbors-before.private.json',json.loads(subprocess.check_output(['docker','inspect',*subprocess.check_output(['docker','ps','-q'],text=True).split()])))
for path,name in [(pathlib.Path('/home/daniel/config/llama-swap/config.yaml'),'config.yaml.before.private'),(pathlib.Path('/home/daniel/config/litellm/config.yaml'),'litellm.yaml.before.private')]:
 p=R/name
 data=subprocess.check_output(['sudo','-n','cat',str(path)])
 if p.exists():assert p.read_bytes()==data,'Configuration changed during staging'
 else:p.write_bytes(data);p.chmod(0o600)
subprocess.run(['sudo','-n','install','-d','-o','1000','-g','1000','-m','0755',str(D)],check=True)
for src,dst in [(B/'models/Qwen3.8-27B-W4A16-AutoRound-fast',D/'target'),(B/'drafter',D/'drafter')]:
 subprocess.run(['sudo','-n','mkdir','-p',str(dst)],check=True)
 subprocess.run(['sudo','-n','cp','-aln',str(src)+'/.',str(dst)+'/'],check=True)
# Mutable compilation caches have their own files, independent of benchmark data.
(D/'cache').mkdir(exist_ok=True)
for src in (B/'cache').iterdir():
 if src.name!='huggingface':subprocess.run(['sudo','-n','cp','-an',str(src),str(D/'cache')+'/'],check=True)
for name in ['base-model-manifest.json','fast-model-manifest.json','drafter-manifest.json']:shutil.copy2(B/name,R/name)
(R/'models').mkdir(exist_ok=True);(R/'models/Qwen3.8-27B-W4A16-AutoRound-fast').symlink_to(D/'target');(R/'drafter').symlink_to(D/'drafter');(R/'cache').symlink_to(D/'cache')
save('staging.json',{'time':time.time(),'data_dir':str(D),'image_id':image['Id'],'model_config_sha256':hashlib.sha256((D/'target/config.json').read_bytes()).hexdigest(),'source_commit':'6ab9bd05cb84b538a6595d634f3e337ac8a80856'})
print('FRESH_ROLLBACK_AND_STAGING_READY',flush=True)
