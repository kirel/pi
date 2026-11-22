import io,tarfile,json,pathlib,sys,os,tempfile,shutil
r=pathlib.Path('/opt/litellm-remote');dest=r/'cpa-auths';backup=pathlib.Path(tempfile.mkdtemp(prefix='cpa-consolidation-',dir=r));backup.chmod(0o700)
shutil.copytree(dest,backup/'auths');shutil.copy2(r/'cpa-config.yaml',backup/'cpa-config.yaml');shutil.copy2(r/'compose.json',backup/'compose.json')
added=0
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|') as t:
 for m in t:
  assert m.isfile() and '/' not in m.name and m.name.endswith('.json')
  raw=t.extractfile(m).read();a=json.loads(raw);assert a.get('type')=='claude'
  p=dest/m.name
  if p.exists():continue
  # Native account prefix prevents routing to Antigravity or other Claude credentials.
  a['prefix']='claude-pro'
  fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'w') as f:json.dump(a,f)
  added+=1
print(json.dumps({'imported_claude_credentials':added,'backup':str(backup)}))
