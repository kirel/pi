#!/usr/bin/env python3
"""Targeted approved Local preload/bootstrap change; run remotely with sudo.
Backups remain root-only on AI Lab; no credentials are emitted.
"""
from pathlib import Path
import copy,datetime,hashlib,json,os,shutil,subprocess,yaml
B=Path('/opt/hermes-agents/local/data')
D=Path('/var/backups/hermes-local-shopping-preload-ordinal8-20261113')
RULE='Daniel möchte im Profil default bei jeder Einkaufsliste-Anfrage vor Todoist-Aktionen beide Skills geladen haben: einkaufsliste und einkaufsliste-patches (skill_view). Diese lokale Zusatzregel gilt nicht für andere Nutzer; der geteilte Hauptskill bleibt unverändert und read-only.'
NEW='Daniel möchte im Profil default bei jeder Einkaufsliste-Anfrage vor Todoist-Aktionen beide Skills geladen haben: einkaufsliste und einkaufsliste-patches. Erfolgreiches natives skills.auto_load zählt als geladen; skill_view nur, wenn der jeweilige vollständige Skill noch nicht geladen ist. Diese lokale Zusatzregel gilt nicht für andere Nutzer; der geteilte Hauptskill bleibt unverändert und read-only.'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def jhash(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def outside(c):
 c=copy.deepcopy(c);c.get('skills',{}).pop('auto_load',None);return c
def containers():
 ids=subprocess.check_output(['docker','ps','-q'],text=True).split()
 return {v['Name'].lstrip('/'):{'id':v['Id'],'image':v['Image'],'started':v['State']['StartedAt'],'mounts_hash':jhash(v['Mounts'])} for v in json.loads(subprocess.check_output(['docker','inspect',*ids],text=True))}
config=B/'config.yaml';user=B/'memories/USER.md'
assert not D.exists(),'one-shot backup exists: inspect before any retry'
cfg=yaml.safe_load(config.read_text());before_user=user.read_text();assert before_user.count(RULE)==1
prior=cfg.get('skills',{}).get('auto_load',[]);assert isinstance(prior,list)
wanted=list(prior)
for n in ['einkaufsliste','einkaufsliste-patches']:
 if n not in wanted:wanted.append(n)
# Exact existing canonical files must remain unchanged.
files=[Path('/home/daniel/projects/agent-skills/skills/family/einkaufsliste/SKILL.md'),B/'skills/einkaufsliste-patches/SKILL.md',Path('/home/daniel/config/litellm/config.yaml'),Path('/home/daniel/config/llama-swap/config.yaml')]
files=[f for f in files if f.exists()]
hashes={str(f):digest(f) for f in files};before_containers=containers()
D.mkdir(mode=0o700)
for src,name in [(config,'config.yaml'),(user,'USER.md')]:
 shutil.copyfile(src,D/name);os.chmod(D/name,0o600)
(D/'state.json').write_text(json.dumps({'prior_auto_load':prior,'outside_config_hash':jhash(outside(cfg)),'immutable_hashes':hashes,'containers':before_containers},indent=2));os.chmod(D/'state.json',0o600)
# Native supported setter only, correct home and runtime user.
r=subprocess.run(['docker','exec','--user','hermes','--env','HERMES_HOME=/opt/data','hermes-local','/opt/hermes/.venv/bin/hermes','config','set','skills.auto_load',json.dumps(wanted)],capture_output=True,text=True)
assert r.returncode==0,'native config setter failed; output suppressed'
after=yaml.safe_load(config.read_text());assert after.get('skills',{}).get('auto_load')==wanted
assert outside(after)==outside(cfg),'non-autoload semantic config change: stop before HA'
# Re-read immediately before surgical Local USER write, preserve ownership/mode.
assert user.read_text()==before_user,'concurrent USER edit; do not overwrite'
st=user.stat();temp=user.with_name('USER.md.ordinal8-tmp')
with temp.open('x') as f:f.write(before_user.replace(RULE,NEW))
os.chmod(temp,st.st_mode & 0o777);os.chown(temp,st.st_uid,st.st_gid);os.replace(temp,user)
assert user.read_text()==before_user.replace(RULE,NEW)
assert {str(f):digest(f) for f in files}==hashes
assert containers()==before_containers,'container changes detected'
resolve=subprocess.run(['docker','exec','--user','hermes','--env','HERMES_HOME=/opt/data','hermes-local','/opt/hermes/.venv/bin/python','-c','import json; from agent.skill_commands import resolve_auto_load_skills; print(json.dumps(resolve_auto_load_skills()))'],text=True,capture_output=True,check=True)
assert json.loads(resolve.stdout)==wanted
print(json.dumps({'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'backup':str(D),'auto_load_before':prior,'auto_load_after':wanted,'config_before_sha256':digest(D/'config.yaml'),'config_after_sha256':digest(config),'outside_config_hash':jhash(outside(after)),'outside_config_unchanged':True,'user_before_sha256':digest(D/'USER.md'),'user_after_sha256':digest(user),'user_only_exact_rule_changed':True,'native_resolved':json.loads(resolve.stdout),'immutable_hashes':hashes,'containers_before':before_containers,'containers_unchanged':True},ensure_ascii=False))
