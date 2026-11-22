import tarfile,pathlib,sys,os
r=pathlib.Path('/opt/litellm-remote/cpa-usage-data');r.mkdir(mode=0o700,exist_ok=True)
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|') as t:
 for m in t:
  assert m.name=='app.db' and m.isfile()
  p=r/m.name;assert not p.exists(),'Refuse to overwrite existing history'
  fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  with os.fdopen(fd,'wb') as f:
   import shutil;shutil.copyfileobj(t.extractfile(m),f)
print('Consistent Keeper SQLite history transferred privately')
