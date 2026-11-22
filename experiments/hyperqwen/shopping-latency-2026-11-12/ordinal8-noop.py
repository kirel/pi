#!/usr/bin/env python3
"""One real HA -> Local no-op validation, no shopping/device intent.
No repeated trial; requires explicit --execute-noop. Results contain only test data.
"""
import pathlib,subprocess,json,sys
p=pathlib.Path(__file__).resolve().parent
assert '--execute-noop' in sys.argv
assert not (p/'ordinal8-noop-result.json').exists(),'do not repeat the real check'
remote=r'''
import time,json,subprocess
v=json.loads(subprocess.check_output(['docker','inspect','Qwen3.8-27B-Instruct-AutoRound-vLLM'],text=True))[0]
assert v['State']['Running'],'stop: do not trigger model load'
# Credentials remain in their existing ha-mcp environment.
source=r"""
import os,httpx,time,json,uuid
marker='ordinal8-preload-'+uuid.uuid4().hex[:12]
text='Dies ist ausschließlich eine nicht ausführende technische Prüfung. Kennung '+marker+'. Antworte exakt mit PRÜFUNG OK. Verwende keinerlei Werkzeuge, auch keine Skill-Werkzeuge oder Werkzeugsuche. Lies oder ändere keine Einkaufslisten und führe keine Geräteaktionen aus. Keine Erinnerung speichern.'
a=time.time()
with httpx.Client(base_url=os.environ['HOMEASSISTANT_URL'].rstrip('/'),headers={'Authorization':'Bearer '+os.environ['HOMEASSISTANT_TOKEN']},timeout=120) as c:
 r=c.post('/api/conversation/process',json={'agent_id':'conversation.local_hermes_hermes_local_ai_agent','text':text,'language':'de'})
 b=time.time();r.raise_for_status();j=r.json()
 speech=j.get('response',{}).get('speech',{}).get('plain',{}).get('speech','')
 print(json.dumps({'marker':marker,'ha_conversation_id':j.get('conversation_id'),'start_epoch':a,'stop_epoch':b,'seconds':b-a,'http_status':r.status_code,'response_type':j.get('response',{}).get('response_type'),'speech':speech}))
"""
r=subprocess.run(['docker','exec','-i','ha-mcp','python','-'],input=source,text=True,capture_output=True)
assert r.returncode==0,'HA no-op request failed: no blind retry'
print(r.stdout)
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','daniel@192.168.50.10','python3 -'],input=remote,text=True,capture_output=True)
if r.returncode:print(r.stderr);raise SystemExit(r.returncode)
j=json.loads(r.stdout);(p/'ordinal8-noop-result.json').write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n');print(json.dumps(j,ensure_ascii=False))
