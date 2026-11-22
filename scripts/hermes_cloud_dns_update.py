#!/usr/bin/env python3
"""Change one existing cloud Hermes namespace's DNS without changing images/state."""
import argparse, copy, datetime, http.client, json, os, pathlib, re, shutil, socket, subprocess, time

class Connection(http.client.HTTPConnection):
    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.connect('/var/run/docker.sock')

def api(method,path,body=None):
    c=Connection('localhost',timeout=150)
    c.request(method,path,json.dumps(body) if body is not None else None,{'Content-Type':'application/json'})
    r=c.getresponse(); data=r.read()
    if r.status>=300:
        detail=json.loads(data).get('message','')
        safe_detail=detail if detail.startswith('conflicting options:') else ''
        raise RuntimeError(f'Docker {method} {path.split("?")[0]} HTTP {r.status} {safe_detail}')
    return json.loads(data) if data else None

def create(info,name,namespace=None,dns=None):
    body=copy.deepcopy(info['Config']); body['Image']=info['Image']
    body['HostConfig']=copy.deepcopy(info['HostConfig'])
    if namespace:
        # Docker inherits hostname from the shared network namespace.
        body.pop('Hostname',None); body.pop('Domainname',None)
        body.pop('ExposedPorts',None)  # Inherited image metadata must not be an explicit publish request.
        body['HostConfig']['NetworkMode']='container:'+namespace
    else:
        body['HostConfig']['Dns']=dns
        body['NetworkingConfig']={'EndpointsConfig':{}}
        for net,ep in info['NetworkSettings']['Networks'].items():
            body['NetworkingConfig']['EndpointsConfig'][net]={
                'IPAMConfig':ep.get('IPAMConfig'),
                'Aliases':[v for v in ep.get('Aliases',[]) or [] if v not in (info['Id'],info['Id'][:12])]}
    return api('POST','/containers/create?name='+name,body)['Id']

p=argparse.ArgumentParser()
p.add_argument('--agent',required=True,choices=['multipurpose','anna','sabine','marian','nele'])
p.add_argument('--dns',action='append',required=True)
p.add_argument('--apply',action='store_true')
a=p.parse_args()
names=['ts-hermes-'+a.agent,'hermes-'+a.agent,'caddy-hermes-'+a.agent]
old={n:api('GET','/containers/'+n+'/json') for n in names}
assert all(x['State']['Running'] for x in old.values()), 'Expected running three-container group'
assert all(old[n]['HostConfig']['NetworkMode']=='container:'+old[names[0]]['Id'] for n in names[1:])
print(a.agent,'DNS',old[names[0]]['HostConfig']['Dns'],'->',a.dns,flush=True)
if old[names[0]]['HostConfig']['Dns']==a.dns:
    print('Already converged'); raise SystemExit(0)
if not a.apply: raise SystemExit(0)
os.umask(0o077)
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
backup=pathlib.Path('/var/backups')/('hermes-dns-'+a.agent+'-'+stamp)
backup.mkdir(mode=0o700)
(backup/'containers.json').write_text(json.dumps(old))
compose=pathlib.Path('/opt/hermes-agents/docker-compose.yml')
shutil.copy2(compose,backup/'docker-compose.yml')
text=compose.read_text()
match=re.search(r'(?ms)^  '+re.escape(names[0])+r':.*?(?=^  [^\s][^:]*:|\Z)',text)
assert match, 'Missing compose sidecar'
block,count=re.subn(r'(?m)^    dns:\n(?:^ {4,6}-[^\n]*\n)+','    dns:\n'+''.join('      - '+json.dumps(v)+'\n' for v in a.dns),match.group())
assert count==1, 'Expected one DNS list'
candidate=text[:match.start()]+block+text[match.end():]
(backup/'compose-candidate.yml').write_text(candidate)
r=subprocess.run(['docker','compose','-f',str(backup/'compose-candidate.yml'),'config','--quiet'],capture_output=True)
assert r.returncode==0, 'Compose candidate rejected'
# Validate both shared-namespace create requests before interrupting running services.
for n in names[1:]:
    probe=n+'-dns-preflight'
    probe_id=create(old[n],probe,namespace=old[names[0]]['Id'])
    api('DELETE','/containers/'+probe_id)
retained={n:n+'-before-dns-'+stamp.lower() for n in names}
for n in reversed(names): api('POST','/containers/'+n+'/stop?t=90')
# Preserve each sidecar's stopped authentication state before it is reused.
for mount in old[names[0]]['Mounts']:
    if mount['Destination']=='/var/lib/tailscale':
        shutil.copytree(mount['Source'],backup/'tailscale-state')
for n in names: api('POST','/containers/'+n+'/rename?name='+retained[n])
try:
    ts=create(old[names[0]],names[0],dns=a.dns)
    api('POST','/containers/'+names[0]+'/start')
    for attempt in range(60):
        r=subprocess.run(['docker','exec',names[0],'tailscale','status','--json'],capture_output=True)
        if r.returncode==0 and json.loads(r.stdout).get('BackendState')=='Running': break
        time.sleep(1)
    else: raise RuntimeError('Sidecar did not recover')
    for n in names[1:]:
        create(old[n],n,namespace=ts); api('POST','/containers/'+n+'/start')
    for n in names:
        actual=api('GET','/containers/'+n+'/json')
        assert actual['Image']==old[n]['Image'] and actual['Config']['Env']==old[n]['Config']['Env']
        assert actual['HostConfig']['Binds']==old[n]['HostConfig']['Binds']
    compose.write_text(candidate)
    compose.chmod(0o600)
except Exception:
    for n in reversed(names): subprocess.run(['docker','rm','-f',n],capture_output=True)
    for n in names:
        api('POST','/containers/'+retained[n]+'/rename?name='+n)
        api('POST','/containers/'+n+'/start')
    raise
# Keep stopped old containers through acceptance; inspect backups also allow recreation.
(backup/'retained-names.json').write_text(json.dumps(retained))
print('Applied',a.agent,'same images/env/mounts; private rollback',backup,flush=True)
