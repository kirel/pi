import pathlib,sqlite3,tempfile,tarfile,sys,os
r=pathlib.Path('/home/nuc/config/cpa-usage-keeper');fd,p=tempfile.mkstemp(prefix='cpa-keeper-consistent-',suffix='.db');os.close(fd)
try:
 with sqlite3.connect('file:'+str(r/'app.db')+'?mode=ro',uri=True) as src, sqlite3.connect(p) as dst:src.backup(dst)
 with tarfile.open(fileobj=sys.stdout.buffer,mode='w|') as t:t.add(p,arcname='app.db')
finally:os.unlink(p)
