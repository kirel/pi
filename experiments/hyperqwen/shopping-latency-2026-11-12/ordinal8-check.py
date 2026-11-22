#!/usr/bin/env python3
"""Offline acceptance checks for the completed ordinal8 deployment; no network/writes."""
import pathlib,json,ast
p=pathlib.Path(__file__).resolve().parent
load=lambda n:json.loads((p/n).read_text())
a=load('ordinal8-local-result.json');h=load('ordinal8-ha-result.json');n=load('ordinal8-noop-result.json');v=load('ordinal8-verification.json');c=load('ordinal8-ha-chatlog.json')
assert a['native_resolved']==a['auto_load_after']==v['autoload']==['einkaufsliste','einkaufsliste-patches']
assert a['outside_config_unchanged'] and a['user_only_exact_rule_changed']
assert h['only_prompt_changed'] and h['other_prompt_guidance_preserved'] and h['old_embedded_copy_absent']
assert h['prompt_before_chars']==11372 and h['prompt_after_chars']==6084
assert v['canonical_full_skill_occurrences']=={'einkaufsliste':1,'einkaufsliste-patches':1}
assert v['new_local_rule_in_actual_prefix'] and v['old_reload_rule_absent']
assert v['tool_calls']==[] and v['api_call_count']==1 and v['assistant_exact_noop_response']
assert v['all_other_local_config_values_unchanged'] and v['model_gateway_and_canonical_hashes_unchanged']
assert v['containers_and_mounts_unchanged'] and v['container_count']==22 and v['ha_pipeline_agent_and_exposure_unchanged']
assert c['available'] and c['canonical_preload_guidance_present'] and c['stale_embedded_skill_absent']
assert c['actual_ha_system_chars']==6138 and c['roles']==['system','user','assistant']
assert n['http_status']==200 and n['speech']=='PRÜFUNG OK'
assert abs(n['seconds']-(n['stop_epoch']-n['start_epoch']))<1e-8
assert len(v['llm'])==1 and v['llm'][0]['model_group']=='home-hermes' and v['llm'][0]['status']=='success'
assert v['llm'][0]['completion_details']['reasoning_tokens']==59
for f in p.glob('ordinal8-*.py'):ast.parse(f.read_text())
print('PASS: production readbacks, actual HA/Local prompts, no tools, unchanged model/runtime, script syntax. No shopping speedup asserted.')
