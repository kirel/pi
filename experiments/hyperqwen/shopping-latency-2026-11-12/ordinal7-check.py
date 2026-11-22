#!/usr/bin/env python3
"""Offline checks against captured installed Hermes functions; no Hermes imports/I/O."""
import ast,json,pathlib,types,sys,os,logging
p=pathlib.Path(__file__).resolve().parent
e=json.loads((p/'ordinal7-evidence.json').read_text())
def function(file,name,scope):
    rows=e['installed_source'][file]['excerpts']
    start_row=next(i for i,r in enumerate(rows) if r['text'].startswith('def '+name+'('))
    chunk=[]
    for r in rows[start_row:]:
        if chunk and r['line'] != chunk[-1]['line']+1: break
        chunk.append(r)
    text='\n'.join(r['text'] for r in chunk)
    # Excerpts consist of complete functions plus other fragments; isolate by def boundary.
    lines=text.splitlines();start=next(i for i,l in enumerate(lines) if l.startswith('def '+name+'('))
    stop=next((i for i in range(start+1,len(lines)) if lines[i].startswith('def ') or lines[i].startswith('class ')),len(lines))
    src='from __future__ import annotations\n'+'\n'.join(lines[start:stop])
    node=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef))
    mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),node],type_ignores=[])
    exec(compile(ast.fix_missing_locations(mod),'captured:'+file,'exec'),scope)
    return scope[name]
resolve=function('agent/skill_commands.py','resolve_auto_load_skills',{})
assert resolve({'skills':{'auto_load':[' einkaufsliste ','einkaufsliste-patches','einkaufsliste',None,'']}})==['einkaufsliste','einkaufsliste-patches']
assert resolve({'skills':{'auto_load':'einkaufsliste'}})==[]
assert resolve({})==[]
# Source-only API check: incoming HA temperature is not forwarded as an agent override.
f=function('gateway/platforms/api_server.py','_request_agent_overrides',{'_clean_request_string':lambda x:x.strip() if isinstance(x,str) else None})
assert f({'model':'hermes-local','temperature':0.6,'top_p':0.3},virtual_model='hermes-local')=={}
# Native preload resolves once; skip-context and disabled skill toolsets gate it.
calls=[]
fake=types.ModuleType('agent.skill_commands')
fake.build_auto_load_prompt=lambda **kw:(calls.append(kw) or ('IMMUTABLE FIXTURE SKILL',['einkaufsliste'],[]))
sys.modules['agent.skill_commands']=fake
scope={'os':os,'is_truthy_value':lambda v:v=='1','logger':logging.getLogger('offline'),'_agent_home':lambda a:'/fixture'}
auto=function('agent/system_prompt.py','_auto_load_parts',scope)
a=types.SimpleNamespace(valid_tool_names={'skill_view'},session_id='fixture')
assert auto(a)==['IMMUTABLE FIXTURE SKILL'] and auto(a)==['IMMUTABLE FIXTURE SKILL'] and len(calls)==1
assert auto(types.SimpleNamespace(valid_tool_names={'skill_view'},skip_context_files=True))==[]
assert auto(types.SimpleNamespace(valid_tool_names=set()))==[]
assert e['ha']['template_markers']==[]
assert e['ha_native']['entity']['config_entry_id']==e['ha']['entry_id']
assert e['ha_native']['entity']['config_subentry_id']==e['ha']['subentry_id']
print('PASS: 10 assertions; installed resolver, API sampling omission, once-only preload/gates, HA linkage. No inference or production writes.')
