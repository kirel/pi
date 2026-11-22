import io,tarfile,json,pathlib,sys
r=pathlib.Path('/home/nuc/config/cpa/auths')
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|') as t:
 for p in r.glob('*.json'):
  a=json.loads(p.read_bytes())
  if a.get('type')=='claude':t.add(p,arcname=p.name)
