#!/usr/bin/env python3
"""Publish shopping rules, the background sorter and the Assist MCP endpoint.

Reuses the n8n MCP connection and node helpers of deploy.py. Workflow IDs are
recorded in rules_sorter_workflows.json; reruns update those workflows in place.
"""
import json, pathlib, sys, uuid
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from deploy import call, node, code, condition  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
SAVED = ROOT / 'scripts/shopping/rules_sorter_workflows.json'
SNAPSHOT_ID = 'DvIUXUvO0fGnXseG'   # raw Todoist snapshot (also used by Apply)
APPLY_ID = 'woGpVPKNAKntvUJY'      # verified writes
HERMES_MCP_ID = 'iwne0jSsKHaOLMj0' # bearer endpoint behind LiteLLM `shopping`
RULES_TABLE = {'__rl': True, 'mode': 'id', 'value': 'AU13ypVqU2D3oFaD'}  # "Einkaufsliste Hinweise"
LITELLM_CREDENTIAL = {'httpHeaderAuth': {'id': 'vxYskXGOTMRQMsVe', 'name': 'LiteLLM n8n-shopping (home-shopping)'}}
SORT_WEBHOOK = 'shopping-sort'
SETTINGS = {'executionOrder': 'v1', 'saveDataErrorExecution': 'all', 'saveDataSuccessExecution': 'none',
            'callerPolicy': 'workflowsFromSameOwner'}

RULES_DESCRIPTION = (
    'Household shopping rules (sections, brands, preferences), e.g. "Pflanzenmilch kommt in Konserven" or '
    '"Eier bleiben ohne Sektion". action=list returns all rules with id; action=add stores one concise German rule '
    '(only when the user explicitly asks to remember a rule); action=remove deletes the rule with that id. '
    'Rules are applied by the background sorter and should be honoured when editing the list.')
SNAPSHOT_DESCRIPTION = (
    'Read the shared Einkaufsliste: all open tasks, live sections, household rules and a compact by_section overview. '
    'No inputs, no changes. Check complete=true before treating this as the full list.')
SORT_DESCRIPTION = (
    'Start the background sorter now. It assigns unsorted shopping items to sections using the household rules '
    'and finishes within about a minute. No inputs.')


def wf_call(name, workflow_id, inputs=None):
    params = {'workflowId': {'__rl': True, 'mode': 'id', 'value': workflow_id},
              'workflowInputs': {'mappingMode': 'defineBelow', 'value': inputs or {}, 'matchingColumns': [], 'schema': []},
              'options': {'waitForSubWorkflow': True}}
    return node(name, 'n8n-nodes-base.executeWorkflow', 1.3, params)


def table(name, operation, **params):
    return node(name, 'n8n-nodes-base.dataTable', 1.1, {'resource': 'row', 'operation': operation,
                                                         'dataTableId': RULES_TABLE, **params})


def link(connections, pairs, index=0):
    for a, b in pairs:
        main = connections.setdefault(a, {'main': []})['main']
        while len(main) <= index:
            main.append([])
        main[index].append({'node': b, 'type': 'main', 'index': 0})


def layout(nodes):
    for i, n in enumerate(nodes):
        n['position'] = [(i % 6) * 240, (i // 6) * 240]
    return nodes


def rules_workflow():
    nodes = [
        node('Start', 'n8n-nodes-base.executeWorkflowTrigger', 1.1,
             {'workflowInputs': {'values': [{'name': 'query', 'type': 'object'}]}}),
        code('Validate', """const q=$('Start').first().json.query||{};
const action=q.action||'list';
if(!['list','add','remove'].includes(action)) throw new Error('action must be list, add or remove');
const rule=typeof q.rule==='string'?q.rule.trim():'';
if(action==='add'&&(!rule||rule.length>300)) throw new Error('add needs a rule (1-300 characters)');
const id=Number(q.id);
if(action==='remove'&&!Number.isInteger(id)) throw new Error('remove needs the numeric rule id from list');
return [{json:{action,rule,id}}];"""),
        condition('Add?', "={{ $json.action === 'add' }}"),
        condition('Remove?', "={{ $json.action === 'remove' }}"),
        table('Insert rule', 'insert', columns={
            'mappingMode': 'defineBelow', 'value': {'Hinweis': "={{ $('Validate').first().json.rule }}"},
            'matchingColumns': [], 'schema': [{'id': 'Hinweis', 'displayName': 'Hinweis', 'required': False,
                                               'defaultMatch': False, 'display': True, 'type': 'string',
                                               'canBeUsedToMatch': True}],
            'attemptToConvertTypes': False, 'convertFieldsToString': False}, options={}),
        {**table('Delete rule', 'deleteRows', matchType='allConditions', filters={'conditions': [
            {'keyName': 'id', 'condition': 'eq', 'keyValue': "={{ $('Validate').first().json.id }}"}]}, options={}),
         'alwaysOutputData': True},
        {**table('Read rules', 'get', returnAll=True, options={}), 'alwaysOutputData': True, 'executeOnce': True},
        code('Result', """const v=$('Validate').first().json;
const rules=$input.all().map(i=>i.json).filter(r=>r.id!==undefined&&typeof r.Hinweis==='string'&&r.Hinweis.trim())
 .map(r=>({id:r.id,rule:r.Hinweis.trim()}));
const removed=v.action==='remove'?!rules.some(r=>r.id===v.id):undefined;
return [{json:{action:v.action,ok:v.action!=='remove'||removed,rules}}];"""),
    ]
    c = {}
    link(c, [('Start', 'Validate'), ('Validate', 'Add?'), ('Add?', 'Insert rule'), ('Remove?', 'Delete rule'),
             ('Insert rule', 'Read rules'), ('Delete rule', 'Read rules'), ('Read rules', 'Result')])
    link(c, [('Add?', 'Remove?'), ('Remove?', 'Read rules')], 1)
    return {'name': 'Shopping: Regeln', 'nodes': layout(nodes), 'connections': c,
            'settings': {**SETTINGS, 'executionTimeout': 30}}


def snapshot_rules_workflow():
    nodes = [
        node('Start', 'n8n-nodes-base.executeWorkflowTrigger', 1.1, {'inputSource': 'passthrough'}),
        wf_call('Snapshot', SNAPSHOT_ID),
        {**table('Read rules', 'get', returnAll=True, options={}), 'alwaysOutputData': True, 'executeOnce': True},
        code('Combine', """const s=$('Snapshot').first().json;
const rules=$input.all().map(i=>i.json).filter(r=>typeof r.Hinweis==='string'&&r.Hinweis.trim()).map(r=>r.Hinweis.trim());
const names=Object.fromEntries(s.sections.map(x=>[x.id,x.name]));
const groups={};
for(const t of s.tasks){const k=names[t.sectionId]||'Ohne Abschnitt';(groups[k]=groups[k]||[]).push(t.description?`${t.content} (${t.description})`:t.content);}
return [{json:{...s,rules,by_section:groups}}];"""),
    ]
    c = {}
    link(c, [('Start', 'Snapshot'), ('Snapshot', 'Read rules'), ('Read rules', 'Combine')])
    return {'name': 'Shopping: Snapshot mit Regeln', 'nodes': layout(nodes), 'connections': c,
            'settings': {**SETTINGS, 'executionTimeout': 60}}


SORT_PROMPT = (
    'Du sortierst neue Artikel der gemeinsamen Einkaufsliste in die vorhandenen Sektionen (Bereiche im Supermarkt '
    'oder Geschäfte). Die Haushaltsregeln haben immer Vorrang vor deinem Allgemeinwissen. Die bereits einsortierten '
    'Artikel zeigen, wie der Haushalt sortiert. Gib für jeden Artikel genau eine Sektion aus der Liste zurück. '
    'Gib nur dann einen leeren String zurück, wenn eine Regel verlangt, dass der Artikel ohne Sektion bleibt. '
    'Was in keinen Bereich passt, kommt nach "Woanders".')


def sorter_workflow(snapshot_rules_id):
    pick = """const s=$('Snapshot').first().json;
if(s.complete!==true) throw new Error('incomplete snapshot');
const st=$getWorkflowStaticData('global'); st.seen=st.seen||{};
const live=new Set(s.tasks.map(t=>t.id));
for(const id of Object.keys(st.seen)) if(!live.has(id)) delete st.seen[id];
const todo=s.tasks.filter(t=>!t.sectionId&&!t.parentId&&!t.recurring&&!t.uncompletable&&st.seen[t.id]!==t.content);
if(!todo.length) return [];
const names=s.sections.map(x=>x.name);
const byId=Object.fromEntries(s.sections.map(x=>[x.id,x.name]));
const examples=s.tasks.filter(t=>t.sectionId).slice(0,60).map(t=>({artikel:t.content,sektion:byId[t.sectionId]}));
const schema={type:'object',additionalProperties:false,required:['assignments'],properties:{assignments:{type:'array',items:{
 type:'object',additionalProperties:false,required:['id','section'],properties:{id:{type:'string',enum:todo.map(t=>t.id)},
 section:{type:'string',enum:[...names,'']}}}}}};
const request={model:'home-shopping',max_tokens:6000,messages:[{role:'system',content:%s},
 {role:'user',content:JSON.stringify({sektionen:names,regeln:s.rules,bereits_einsortiert:examples,
  neue_artikel:todo.map(t=>({id:t.id,artikel:t.content,details:t.description||''}))})}],
 response_format:{type:'json_schema',json_schema:{name:'sortierung',strict:true,schema}}};
return [{json:{request,todo}}];""" % json.dumps(SORT_PROMPT, ensure_ascii=False)
    plan = """const s=$('Snapshot').first().json, todo=$('Pick').first().json.todo;
const raw=$input.first().json.choices?.[0]?.message?.content||'';
let out; try{out=JSON.parse(raw);}catch(e){throw new Error('sorter returned no JSON');}
const names=new Set(s.sections.map(x=>x.name)), byId=Object.fromEntries(todo.map(t=>[t.id,t]));
const decisions={}, operations=[];
for(const a of out.assignments||[]){
 const t=byId[a.id]; if(!t||a.id in decisions) continue;
 if(a.section===''){decisions[a.id]='';continue;}
 if(!names.has(a.section)) continue;
 decisions[a.id]=a.section;
 operations.push({action:'move',id:t.id,section:a.section,
  expected:{id:t.id,content:t.content,description:t.description||'',sectionId:null}});
}
return [{json:{decisions,query:{request_id:s.request_id,operations}}}];"""
    record = """const p=$('Plan').first().json, todo=$('Pick').first().json.todo;
const st=$getWorkflowStaticData('global'); st.seen=st.seen||{};
const results=$('Apply').isExecuted?($('Apply').first().json.results||[]):[];
const status=$('Apply').isExecuted?($('Apply').first().json.status||($('Apply').first().json.verified?'verified':'partial')):'skipped';
const verified=new Set(results.filter(r=>r.status==='verified'||r.status==='already_present').map(r=>r.id));
const done=[];
for(const t of todo){
 const d=p.decisions[t.id];
 if(d===''||(d&&verified.has(t.id))){st.seen[t.id]=t.content;done.push({artikel:t.content,sektion:d||'ohne'});}
}
return [{json:{status,sorted:done,open:todo.length-done.length}}];"""
    nodes = [
        # Fallback only; HA automation einkaufsliste_sortieren triggers the webhook on new items.
        node('Hourly fallback', 'n8n-nodes-base.scheduleTrigger', 1.2,
             {'rule': {'interval': [{'field': 'hours', 'hoursInterval': 1}]}}),
        {**node('Sort now', 'n8n-nodes-base.webhook', 2,
                {'httpMethod': 'POST', 'path': SORT_WEBHOOK, 'responseMode': 'onReceived', 'options': {}}),
         'webhookId': str(uuid.uuid4())},
        wf_call('Snapshot', snapshot_rules_id),
        code('Pick', pick),
        {**node('Classify', 'n8n-nodes-base.httpRequest', 4.3, {
            'method': 'POST', 'url': 'https://litellm.kirelabs.org/v1/chat/completions',
            'authentication': 'genericCredentialType', 'genericAuthType': 'httpHeaderAuth',
            'sendBody': True, 'specifyBody': 'json', 'jsonBody': '={{ JSON.stringify($json.request) }}',
            'options': {'timeout': 180000}}), 'credentials': LITELLM_CREDENTIAL},
        code('Plan', plan),
        condition('Moves?', '={{ $json.query.operations.length > 0 }}'),
        wf_call('Apply', APPLY_ID, {'query': '={{ $json.query }}'}),
        code('Record', record),
    ]
    # Apply's trigger declares one object input named query.
    apply_node = next(n for n in nodes if n['name'] == 'Apply')
    apply_node['parameters']['workflowInputs']['schema'] = [
        {'id': 'query', 'displayName': 'query', 'required': False, 'defaultMatch': False, 'display': True,
         'canBeUsedToMatch': True, 'type': 'object'}]
    c = {}
    link(c, [('Hourly fallback', 'Snapshot'), ('Sort now', 'Snapshot'), ('Snapshot', 'Pick'), ('Pick', 'Classify'),
             ('Classify', 'Plan'), ('Plan', 'Moves?'), ('Moves?', 'Apply'), ('Apply', 'Record')])
    link(c, [('Moves?', 'Record')], 1)
    return {'name': 'Shopping: Sortieren', 'nodes': layout(nodes), 'connections': c,
            'settings': {**SETTINGS, 'executionTimeout': 300}}


def sort_now_workflow():
    nodes = [
        node('Start', 'n8n-nodes-base.executeWorkflowTrigger', 1.1, {'inputSource': 'passthrough'}),
        node('Trigger sorter', 'n8n-nodes-base.httpRequest', 4.3, {
            'method': 'POST', 'url': f'http://127.0.0.1:5678/webhook/{SORT_WEBHOOK}', 'options': {'timeout': 10000}}),
        code('Result', "return [{json:{status:'started',message:'Sorting runs in the background and usually finishes within a minute.'}}];"),
    ]
    c = {}
    link(c, [('Start', 'Trigger sorter'), ('Trigger sorter', 'Result')])
    return {'name': 'Shopping: Sortieren anstoßen', 'nodes': layout(nodes), 'connections': c,
            'settings': {**SETTINGS, 'executionTimeout': 30}}


def tool_nodes(ids):
    no_inputs = {'mappingMode': 'defineBelow', 'value': {}, 'matchingColumns': [], 'schema': [],
                 'attemptToConvertTypes': False, 'convertFieldsToString': False}
    rules_schema = {'type': 'object', 'required': ['action'], 'additionalProperties': False, 'properties': {
        'action': {'type': 'string', 'enum': ['list', 'add', 'remove']},
        'rule': {'type': 'string', 'description': 'New rule text for action=add'},
        # Small voice models often quote numbers; Validate converts and rejects non-integers.
        'id': {'type': ['integer', 'string'], 'description': 'Rule id from list for action=remove'}}}
    return [
        node('shopping_snapshot', '@n8n/n8n-nodes-langchain.toolWorkflow', 2.2, {
            'description': SNAPSHOT_DESCRIPTION,
            'workflowId': {'__rl': True, 'mode': 'id', 'value': ids['snapshot_rules']}, 'workflowInputs': no_inputs}),
        node('shopping_rules', '@n8n/n8n-nodes-langchain.toolWorkflow', 1.3, {
            'name': 'shopping_rules', 'description': RULES_DESCRIPTION, 'source': 'database',
            'workflowId': {'__rl': True, 'mode': 'id', 'value': ids['rules']},
            'specifyInputSchema': True, 'schemaType': 'manual', 'inputSchema': json.dumps(rules_schema)}),
        node('shopping_sort_now', '@n8n/n8n-nodes-langchain.toolWorkflow', 2.2, {
            'description': SORT_DESCRIPTION,
            'workflowId': {'__rl': True, 'mode': 'id', 'value': ids['sort_now']}, 'workflowInputs': no_inputs}),
    ]


def assist_mcp_workflow(ids):
    # Tailnet-only n8n; deliberately unauthenticated because HA's MCP client cannot send a static
    # bearer token. Exposes rules, read and sort trigger only: no direct item writes.
    trigger = {**node('Shopping Assist MCP', '@n8n/n8n-nodes-langchain.mcpTrigger', 2,
                      {'path': 'shopping-assist', 'authentication': 'none'}), 'webhookId': str(uuid.uuid4())}
    tools = tool_nodes(ids)
    c = {t['name']: {'ai_tool': [[{'node': trigger['name'], 'type': 'ai_tool', 'index': 0}]]} for t in tools}
    return {'name': 'Shopping: Assist MCP', 'nodes': layout([trigger, *tools]), 'connections': c,
            'settings': {**SETTINGS, 'executionTimeout': 90}}


def upsert(key, workflow, saved):
    if key in saved:
        current = call('n8n_get_workflow', {'id': saved[key], 'mode': 'full'})['data']
        old = {n['name']: n for n in current['nodes']}
        for n in workflow['nodes']:  # keep node and webhook ids stable across reruns
            if n['name'] in old:
                n['id'] = old[n['name']]['id']
                if 'webhookId' in old[n['name']]:
                    n['webhookId'] = old[n['name']]['webhookId']
        call('n8n_update_full_workflow', {'id': saved[key], **workflow})
    else:
        saved[key] = call('n8n_create_workflow', workflow)['data']['id']
    SAVED.write_text(json.dumps(saved, indent=2) + '\n')
    print(key, saved[key], flush=True)
    return saved[key]


def activate(wid):
    call('n8n_update_partial_workflow', {'id': wid, 'operations': [{'type': 'activateWorkflow'}]})


def extend_hermes_mcp(ids):
    """Point Hermes' snapshot tool at the rules-aware wrapper and add rule/sort tools."""
    front = call('n8n_get_workflow', {'id': HERMES_MCP_ID, 'mode': 'full'})['data']
    present = {n['name'] for n in front['nodes']}
    ops = []
    for t in tool_nodes(ids):
        if t['name'] in present:
            ops.append({'type': 'updateNode', 'nodeName': t['name'],
                        'updates': {'parameters': t['parameters'], 'typeVersion': t['typeVersion']}})
        else:
            ops += [{'type': 'addNode', 'node': t},
                    {'type': 'addConnection', 'source': t['name'], 'target': 'Shopping MCP',
                     'sourceOutput': 'ai_tool', 'targetInput': 'ai_tool'}]
    call('n8n_update_partial_workflow', {'id': HERMES_MCP_ID, 'operations': ops})
    activate(HERMES_MCP_ID)


if __name__ == '__main__':
    saved = json.loads(SAVED.read_text()) if SAVED.exists() else {}
    ids = {'rules': upsert('rules', rules_workflow(), saved),
           'snapshot_rules': upsert('snapshot_rules', snapshot_rules_workflow(), saved)}
    ids['sorter'] = upsert('sorter', sorter_workflow(ids['snapshot_rules']), saved)
    ids['sort_now'] = upsert('sort_now', sort_now_workflow(), saved)
    ids['assist_mcp'] = upsert('assist_mcp', assist_mcp_workflow(ids), saved)
    for key in ('rules', 'snapshot_rules', 'sort_now', 'sorter', 'assist_mcp'):
        activate(ids[key])
    if '--hermes' in sys.argv:
        extend_hermes_mcp(ids)
    print('published', json.dumps(ids), flush=True)
