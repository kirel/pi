#!/usr/bin/env python3
"""Run as root on Dashserv; only sanitized status and aggregate evidence leaves process."""
import http.cookiejar
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import urllib.error
import urllib.request
import yaml
r=Path('/opt/litellm-remote')
env=yaml.safe_load((r/'cpa-keeper.yml').read_text())['services']['cpa-usage-keeper']['environment']
base='https://cpa-usage.kirelabs.org'
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
req=urllib.request.Request(base+'/api/v1/auth/login',data=json.dumps({'password':env['LOGIN_PASSWORD']}).encode(),headers={'Content-Type':'application/json','Origin':base,'X-CPA-Usage-Keeper-Request':'fetch'})
result={'dns':{h:socket.gethostbyname(h) for h in ['cpa.kirelabs.org','cpa-usage.kirelabs.org']}}
with op.open(req,timeout=25) as z:result['keeper_login_http']=z.status;z.read()
for name,path in [('session','/api/v1/auth/session'),('history','/api/v1/usage/overview?range=today')]:
 with op.open(base+path,timeout=25) as z:result['keeper_'+name+'_http']=z.status;z.read()
req=urllib.request.Request('https://cpa.kirelabs.org/v0/management/auth-files',headers={'Authorization':'Bearer '+env['CPA_MANAGEMENT_KEY']})
with urllib.request.urlopen(req,timeout=25) as z:
 a=json.load(z);result['management_http']=z.status;result['providers']=[x.get('provider') for x in a.get('files',[])]
req=urllib.request.Request('https://cpa.kirelabs.org/v0/management/auth-files',headers={})
try:
 urllib.request.urlopen(req,timeout=15);raise AssertionError('Unauthenticated management access')
except urllib.error.HTTPError as e:result['unauthenticated_management_http']=e.code;assert e.code==401
conn=sqlite3.connect('file:'+str(r/'cpa-usage-data/app.db')+'?mode=ro',uri=True)
result['sqlite_integrity']=conn.execute('PRAGMA quick_check').fetchone()[0]
result['history_counts']={t:conn.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['usage_events','usage_events_archive','error_events']}
result['containers']={}
for name in ['litellm-remote-cpa-1','cpa-usage-keeper','litellm-remote-caddy-1','litellm-remote-proxy-1','litellm-remote-postgres-1','litellm-remote-redis-1','n8n']:
 d=json.loads(subprocess.check_output(['docker','inspect',name]))[0]
 result['containers'][name]={'id':d['Id'],'image':d['Config']['Image'],'started':d['State']['StartedAt'],'ports':d['HostConfig']['PortBindings']}
assert result['dns']['cpa.kirelabs.org']=='100.121.44.75'
assert 'claude' in result['providers']
print(json.dumps(result,indent=2))
