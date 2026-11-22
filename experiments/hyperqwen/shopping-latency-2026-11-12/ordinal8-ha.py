#!/usr/bin/env python3
"""One approved exact-subentry reconfigure. Private prompt stays in RAM/protected backup.
No .storage writes. Native flow only, not a config/create discovery flow.
"""
import subprocess,json,pathlib,hashlib,base64,sys
P=pathlib.Path(__file__).resolve().parent
SSH=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no']
ENTRY='01KVRPTJ1FPEA837PXKHHD5251';SUB='01KVRPW602YV1WE2J7WSFJYNP5'
read=r'''
import json,pathlib,os,hashlib
p=pathlib.Path('/home/nuc/config/home-assistant/.storage/core.config_entries')
j=json.loads(p.read_text());e=next(e for e in j['data']['entries'] if e['entry_id']=='01KVRPTJ1FPEA837PXKHHD5251')
s=next(s for s in e['subentries'] if s['subentry_id']=='01KVRPW602YV1WE2J7WSFJYNP5')
d=pathlib.Path('/var/backups/hermes-local-shopping-preload-ordinal8-20261113');d.mkdir(mode=0o700,exist_ok=True)
f=d/'ha-target-entry.json'
if RESUME:
 assert f.exists()
 e=json.loads(f.read_text());s=next(s for s in e['subentries'] if s['subentry_id']=='01KVRPW602YV1WE2J7WSFJYNP5')
else:
 assert not f.exists(),'backup exists: do not blindly retry'
 f.write_text(json.dumps(e,ensure_ascii=False,indent=2));os.chmod(f,0o600)
print(json.dumps({'entry':e,'subentry':s,'backup':str(f)},ensure_ascii=False))
'''
r=subprocess.run(SSH+['root@homelab-nuc.lan','python3 -'],input=read.replace('RESUME',repr(any(v in sys.argv for v in ['--resume-known-llm-default','--readback-only']))),text=True,capture_output=True,check=True)
before=json.loads(r.stdout);old=before['subentry']['data']['prompt']
line='- Einkaufslisten-Anfragen: Der vollständige Skill `einkaufsliste` ist unten bereits geladen. Direkt befolgen, nicht erneut mit skill_view laden.'
new='- Einkaufslisten-Anfragen: Hermes Local lädt die kanonischen Skills `einkaufsliste` und `einkaufsliste-patches` nativ vor. Befolge deren bereits geladenen Volltext; nicht erneut mit `skill_view` laden. Nur wenn der jeweilige Volltext fehlt, diesen Skill nachladen. Bestätige Änderungen ausschließlich nach dem vom Skill verlangten verifizierten Werkzeugergebnis; ohne diesen Nachweis keinen Erfolg behaupten.'
assert old.count(line)==1
start=old.index('\n\nVorab geladener Skill einkaufsliste (Version 4.0.2):')
end=old.index('\nGarage:',start)
updated=old[:start]+old[end:];updated=updated.replace(line,new)
assert '# Einkaufsliste (Todoist)' not in updated and 'Vorab geladener Skill einkaufsliste' not in updated
assert updated.endswith(old[end:])
data={**before['subentry']['data'],'prompt':updated}
# Explicit empty selection prevents the form default ['assist']; integration removes empty key.
if 'llm_hass_api' not in data:data['llm_hass_api']=[]
# Data has no entry credentials; transport through memory to the existing credential consumer.
if '--resume-known-llm-default' in sys.argv:
 current_read="import json,pathlib; j=json.loads(pathlib.Path('/home/nuc/config/home-assistant/.storage/core.config_entries').read_text()); print(json.dumps(next(e for e in j['data']['entries'] if e['entry_id']=='"+ENTRY+"')))"
 cr=subprocess.run(SSH+['root@homelab-nuc.lan','python3 -'],input=current_read,text=True,capture_output=True,check=True)
 cur=json.loads(cr.stdout);wanted=json.loads(json.dumps(before['entry']));cur.pop('modified_at',None);wanted.pop('modified_at',None)
 sd=next(s for s in wanted['subentries'] if s['subentry_id']==SUB)['data'];sd['prompt']=updated;sd['llm_hass_api']=['assist']
 assert cur==wanted,'unexpected concurrent change: no correction write'
payload=base64.b64encode(json.dumps(data,ensure_ascii=False).encode()).decode()
remote=r'''
import httpx,json,os,asyncio,websockets
DATA=json.loads(__import__('base64').b64decode('PAYLOAD'))
ENTRY='01KVRPTJ1FPEA837PXKHHD5251';SUB='01KVRPW602YV1WE2J7WSFJYNP5'
async def main():
 base=os.environ['HOMEASSISTANT_URL'].rstrip('/')
 headers={'Authorization':'Bearer '+os.environ['HOMEASSISTANT_TOKEN']}
 async with httpx.AsyncClient(base_url=base,headers=headers,timeout=30) as c:
  r=await c.post('/api/config/config_entries/subentries/flow',json={'handler':[ENTRY,'conversation'],'subentry_id':SUB});r.raise_for_status();f=r.json()
  assert f['type']=='form' and f['step_id']=='reconfigure',(f.get('type'),f.get('step_id'))
  fields=[v['name'] for v in f['data_schema']]
  assert 'prompt' in fields and set(DATA).issubset(fields),'schema drift: no submission'
  fid=f['flow_id']
  r=await c.post('/api/config/config_entries/subentries/flow/'+fid,json=DATA);r.raise_for_status();out=r.json()
  assert out.get('type')=='abort' and out.get('reason')=='reconfigure_successful',{'type':out.get('type'),'reason':out.get('reason'),'errors':out.get('errors')}
  print(json.dumps({'native_flow_id':fid,'native_step':f['step_id'],'schema_fields':fields,'result_type':out['type'],'reason':out['reason']}))
asyncio.run(main())
'''.replace('PAYLOAD',payload)
if '--readback-only' in sys.argv:
 out={'readback_only':True,'native_write_method':'existing-subentry reconfigure; completed earlier, exact persisted readback below'}
else:
 r=subprocess.run(SSH+['daniel@192.168.50.10','docker exec -i ha-mcp python -'],input=remote,text=True,capture_output=True)
 if r.returncode:
  print('native HA update failed; private output suppressed. Return code',r.returncode)
  # Only exception lines, never payload or prompt.
  print('\n'.join(l for l in r.stderr.splitlines() if l.startswith(('AssertionError','httpx.','KeyError'))))
  raise SystemExit(1)
 out=json.loads(r.stdout)
# Exact readback from canonical persisted target after native async save.
verify=r'''
import pathlib,json,time
p=pathlib.Path('/home/nuc/config/home-assistant/.storage/core.config_entries')
for _ in range(15):
 j=json.loads(p.read_text());e=next(e for e in j['data']['entries'] if e['entry_id']=='01KVRPTJ1FPEA837PXKHHD5251')
 s=next(s for s in e['subentries'] if s['subentry_id']=='01KVRPW602YV1WE2J7WSFJYNP5')
 if 'Vorab geladener Skill einkaufsliste' not in s['data']['prompt'] and 'llm_hass_api' not in s['data']:break
 time.sleep(1)
print(json.dumps(e,ensure_ascii=False))
'''
r=subprocess.run(SSH+['root@homelab-nuc.lan','python3 -'],input=verify,text=True,capture_output=True,check=True)
after=json.loads(r.stdout);expected=json.loads(json.dumps(before['entry']));expected.pop('modified_at',None)
actual=json.loads(json.dumps(after));actual.pop('modified_at',None)
next(s for s in expected['subentries'] if s['subentry_id']==SUB)['data']['prompt']=updated
assert actual==expected,'readback changed fields outside prompt: investigate before proceeding'
h=lambda s:hashlib.sha256(s.encode()).hexdigest()
result={**out,'entry_id':ENTRY,'subentry_id':SUB,'backup':before['backup'],'prompt_before_chars':len(old),'prompt_after_chars':len(updated),'prompt_before_sha256':h(old),'prompt_after_sha256':h(updated),'only_prompt_changed':True,'other_prompt_guidance_preserved':True,'old_embedded_copy_absent':True,'endpoint_unchanged':True,'prompt_new_shopping_line':new,'entry_modified_at':after['modified_at']}
(P/'ordinal8-ha-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
