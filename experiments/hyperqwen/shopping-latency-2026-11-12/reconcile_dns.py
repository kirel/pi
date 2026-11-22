"""One-operation reconciler. Receives source-rendered DNS/firewall on stdin; private rollback on host."""
import pathlib,json,sys,re,subprocess,shutil,sqlite3,os,hashlib,time
import yaml
mode=sys.argv[1];assert mode in ('check','apply','verify','rollback')
cfg=json.load(sys.stdin);dns=cfg['dns'];assert dns==['192.168.50.5','192.168.50.4','100.100.100.100','1.1.1.1']
base=pathlib.Path('/opt/hermes-agents');compose=base/'docker-compose.yml';fw=pathlib.Path('/usr/local/sbin/hermes-docker-firewall')
backup=base/'backups/local-dns-20261112';data=base/'local/data'
def run(argv):
 p=subprocess.run(argv,text=True,capture_output=True)
 if p.returncode:raise RuntimeError('Command failed: '+argv[0]+' '+argv[1])
 return p.stdout
def inspect_all():
 ids=run(['docker','ps','-aq']).split()
 return json.loads(run(['docker','inspect',*ids]))
def safe(xs):return {x['Name'].lstrip('/'):{'id':x['Id'],'image':x['Image'],'started':x['State']['StartedAt'],'restart':x['RestartCount'],'running':x['State']['Running']} for x in xs}
def compose_cmd(*args):return ['docker','compose','-p','hermes-agents','-f',str(compose),*args]
def atomic(path,content):
 tmp=path.with_name(path.name+'.dns-stage');tmp.write_text(content);shutil.copystat(path,tmp);os.replace(tmp,path)
old=compose.read_text();parsed=yaml.safe_load(old)
assert [k for k,v in parsed['services'].items() if v.get('dns')]==['hermes-local']
svc=parsed['services']['hermes-local'];prior=svc['dns']
assert prior in (dns,dns[1:])
pattern=r'(?m)^    dns:\n(?:      - [^\n]+\n)+'
assert len(re.findall(pattern,old))==1
new=re.sub(pattern,'    dns:\n'+''.join('      - '+json.dumps(x)+'\n' for x in dns),old)
check=yaml.safe_load(new);expected=yaml.safe_load(old);expected['services']['hermes-local']['dns']=dns
assert check==expected
newfw=cfg['firewall'];oldfw=fw.read_text()
add=['iptables -A HERMES-EGRESS -s 172.30.50.0/24 -d 192.168.50.5 -p '+p+' --dport 53 -j ACCEPT\n' for p in ('udp','tcp')]
assert newfw==oldfw or newfw==oldfw.replace('iptables -A HERMES-EGRESS -s 172.30.50.0/24 -d 192.168.50.4 -p udp', ''.join(add)+'iptables -A HERMES-EGRESS -s 172.30.50.0/24 -d 192.168.50.4 -p udp')
xs=inspect_all();target=next(x for x in xs if x['Name']=='/hermes-local')
assert run(['docker','image','inspect',target['Config']['Image'],'--format','{{.Id}}']).strip()==target['Image']
rules=[['-s','172.30.50.0/24','-d','192.168.50.5','-p',p,'--dport','53','-j','ACCEPT'] for p in ('udp','tcp')]
def has(rule):return subprocess.run(['iptables','-C','HERMES-EGRESS',*rule],capture_output=True).returncode==0
changed=prior!=dns or oldfw!=newfw or target['HostConfig']['Dns']!=dns or not all(has(r) for r in rules)
if mode=='check':
 print(json.dumps({'changed':False,'would_change':changed,'service':'hermes-local','dns_before':prior,'dns_after':dns,'firewall_additions':add,'compose_only_dns_changed':True,'firewall_only_two_rules_added':True}));sys.exit()
if mode=='verify':
 assert not changed
 before=json.loads((backup/'inspect.json').read_text());now=safe(xs);bs=safe(before)
 assert {k:v for k,v in now.items() if k!='hermes-local'}=={k:v for k,v in bs.items() if k!='hermes-local'}
 oldtarget=next(x for x in before if x['Name']=='/hermes-local')
 assert target['Image']==oldtarget['Image'] and target['Mounts']==oldtarget['Mounts']
 assert sorted(target['Config']['Env'])==sorted(oldtarget['Config']['Env'])
 for name in ('config.yaml','.env'):
  assert (data/name).read_bytes()==(backup/name).read_bytes()
 assert (data/'state.db').stat().st_ino==json.loads((backup/'state-inode.json').read_text())
 current_rules=run(['iptables','-S','HERMES-EGRESS'])
 retained=''.join(line+'\n' for line in current_rules.splitlines() if not ('-d 192.168.50.5/32 ' in line and '--dport 53 ' in line))
 assert retained==(backup/'iptables.before').read_text()
 for f in (backup/'memories').rglob('*'):
  if f.is_file():assert f.read_bytes()==(data/'memories'/f.relative_to(backup/'memories')).read_bytes()
 print(json.dumps({'changed':False,'dns':dns,'neighbor_metadata_unchanged':True,'same_image_mounts_env':True,'config_env_unchanged':True,'state_db_same_inode':True}));sys.exit()
if mode=='rollback':
 atomic(compose,(backup/'compose.before').read_text());atomic(fw,(backup/'firewall.before').read_text())
 for r in rules:
  if has(r):run(['iptables','-D','HERMES-EGRESS',*r])
 run(compose_cmd('config','-q'));run(compose_cmd('up','-d','--no-deps','--no-build','--pull','never','--force-recreate','hermes-local'))
 print(json.dumps({'changed':True,'rollback':True}));sys.exit()
if not changed:print(json.dumps({'changed':False,'already_reconciled':True}));sys.exit()
assert not backup.exists(),'Existing backup: inspect before retry'
backup.mkdir(mode=0o700,parents=True)
(backup/'inspect.json').write_text(json.dumps(xs));os.chmod(backup/'inspect.json',0o600)
for path,name in [(compose,'compose.before'),(fw,'firewall.before'),(data/'config.yaml','config.yaml'),(data/'.env','.env')]:
 shutil.copy2(path,backup/name);os.chmod(backup/name,0o600)
(backup/'state-inode.json').write_text(json.dumps((data/'state.db').stat().st_ino))
shutil.copytree(data/'memories',backup/'memories')
src=sqlite3.connect('file:'+str(data/'state.db')+'?mode=ro',uri=True);dst=sqlite3.connect(str(backup/'state.db'));src.backup(dst);src.close();dst.close();os.chmod(backup/'state.db',0o600)
(backup/'iptables.before').write_text(run(['iptables','-S','HERMES-EGRESS']))
(backup/'input.json').write_text(json.dumps(cfg));(backup/'reconcile.py').write_text(cfg['source'])
# Detect concurrent changes before replacing only the reviewed DNS block/rules.
assert compose.read_text()==old and fw.read_text()==oldfw
atomic(compose,new);atomic(fw,newfw)
run(['sh','-n',str(fw)]);run(compose_cmd('config','-q'))
for index,r in enumerate(rules,4):
 if not has(r):run(['iptables','-I','HERMES-EGRESS',str(index),*r])
assert all(has(r) for r in rules)
run(compose_cmd('up','-d','--no-deps','--no-build','--pull','never','--force-recreate','hermes-local'))
print(json.dumps({'changed':True,'service':'hermes-local','backup':str(backup),'dns':dns,'firewall_added_rules':2,'no_pull_build_dependencies':True}))
