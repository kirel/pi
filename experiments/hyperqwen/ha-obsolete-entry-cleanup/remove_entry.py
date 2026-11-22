"""Run inside existing LiteLLM container; consume only the configured HA credential locally."""
import asyncio,json,pathlib,yaml,aiohttp,sys,time,urllib.parse
ENTRY='01K9GMZRVZXQSQA2Y8RN2TATGK';PIPE='01k9j8yrs21bvnp2ctmy3mbn4k';PREFERRED='01kvrqersdf1m8pen8635te58q';BASE_ENTITY='conversation.home_nano_ai_agent'
async def main():
    cfg=yaml.safe_load(pathlib.Path('/app/config.yaml').read_text());ha=cfg['mcp_servers']['home_assistant'];token=ha['auth_value'];token=token[7:] if token.startswith('Bearer ') else token;base=ha['url'].split('/api/mcp')[0].rstrip('/')
    async with aiohttp.ClientSession(headers={'Authorization':'Bearer '+token},timeout=aiohttp.ClientTimeout(total=120)) as session:
        async with session.get(base+'/api/config') as response:config=await response.json();assert response.status==200 and config['state']=='RUNNING'
        async with session.get(base+'/api/config/config_entries/entry') as response:entries=await response.json();assert response.status==200
        target=next(x for x in entries if x['entry_id']==ENTRY);assert target['domain']=='local_openai'
        async with session.ws_connect(base.replace('https://','wss://').replace('http://','ws://')+'/api/websocket') as ws:
            await ws.receive_json();await ws.send_json({'type':'auth','access_token':token});auth=await ws.receive_json();assert auth['type']=='auth_ok';counter=0
            async def command(kind,**kwargs):
                nonlocal counter
                counter+=1;mid=counter;await ws.send_json({'id':mid,'type':kind,**kwargs})
                while True:
                    result=await ws.receive_json()
                    if result.get('id')==mid:
                        assert result.get('success'), 'HA WebSocket command refused: '+str(result.get('error',{}).get('code'))
                        return result.get('result')
            before=await command('assist_pipeline/pipeline/list')
            pathlib.Path('/tmp/obsolete-ha-pipelines-before.json').write_text(json.dumps(before));pathlib.Path('/tmp/obsolete-ha-pipelines-before.json').chmod(0o600)
            pipelines=before.get('pipelines',before.get('items',[])) if isinstance(before,dict) else before
            target_pipe=next(x for x in pipelines if x['id']==PIPE);assert target_pipe['conversation_engine']==BASE_ENTITY
            pref=before.get('preferred_pipeline',before.get('preferred_item'));assert pref==PREFERRED and pref!=PIPE
            result=await command('assist_pipeline/pipeline/delete',pipeline_id=PIPE)
            async with session.delete(base+'/api/config/config_entries/entry/'+ENTRY) as response:
                status=response.status;deleted=await response.json();assert status==200 and not deleted.get('require_restart',False),'Integration removal requires attention'
            after=await command('assist_pipeline/pipeline/list');remaining=after.get('pipelines',after.get('items',[])) if isinstance(after,dict) else after
            assert {p['id'] for p in remaining}=={p['id'] for p in pipelines}-{PIPE};assert after.get('preferred_pipeline',after.get('preferred_item'))==PREFERRED
            assert {p['id']:p for p in remaining}=={p['id']:p for p in pipelines if p['id']!=PIPE}
        async with session.get(base+'/api/config/config_entries/entry') as response:final_entries=await response.json()
        assert ENTRY not in {x['entry_id'] for x in final_entries};assert {x['entry_id'] for x in final_entries}=={x['entry_id'] for x in entries}-{ENTRY}
        async with session.get(base+'/api/config') as response:health=await response.json();assert health['state']=='RUNNING'
        result={'removed_entry':ENTRY,'removed_pipeline':PIPE,'preferred_pipeline_unchanged':True,'other_pipelines_unchanged':True,'other_entry_ids_unchanged':True,'ha_running':True,'restart_required':False,'time':time.time()};print(json.dumps(result));return result
try:asyncio.run(main())
except Exception as e:print(json.dumps({'passed':False,'error_class':type(e).__name__}));sys.exit(1)
