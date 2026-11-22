"""Run with HA's Python: python check_offline.py scripts.json. No real HA connection."""
import asyncio,json,sys
from homeassistant.core import HomeAssistant,Context
from homeassistant.helpers.script import Script
from homeassistant.helpers import config_validation as cv
E='cover.maveo_connect_stick_garage_door'
async def main():
 configs=json.load(open(sys.argv[1]))
 hass=HomeAssistant('/tmp/garage-offline-unused')
 calls=[]
 hold=asyncio.Event()
 fail=False
 async def actuator(call):
  assert call.data['entity_id']==[E] or call.data['entity_id']==E
  calls.append(call.service)
  if fail: raise RuntimeError('offline actuator failure')
  await hold.wait()
  hass.states.async_set(E,'open' if call.service=='open_cover' else 'closed')
 hass.services.async_register('cover','open_cover',actuator)
 hass.services.async_register('cover','close_cover',actuator)
 def make():
  c=configs['garage_assist_intern']
  return Script(hass,cv.SCRIPT_SCHEMA(c['sequence']),'offline garage','script',script_mode=c['mode'])
 for direction in ['open','closed']:
  source='closed' if direction=='open' else 'open'
  for state in ['open','closed','opening','closing','unknown','unavailable']:
   calls.clear();hold.set();hass.states.async_set(E,state)
   result=await make().async_run({'direction':direction},Context())
   assert len(calls)==int(state==source),(direction,state,calls)
   assert result.variables['result']['confirmed']==(state in [source,direction])
 calls.clear();hold.clear();hass.states.async_set(E,'closed')
 script=make()
 first=asyncio.create_task(script.async_run({'direction':'open'},Context()))
 for _ in range(20):
  await asyncio.sleep(0)
  if calls: break
 assert calls==['open_cover']
 for direction in ['open','closed']:
  assert await script.async_run({'direction':direction},Context()) is None
 assert calls==['open_cover']
 hold.set();await first
 fail=True;hass.states.async_set(E,'closed')
 try: await make().async_run({'direction':'open'},Context())
 except Exception: pass
 else: raise AssertionError('failure swallowed')
 for name in ['garage_auf','garage_zu']:
  cv.SCRIPT_SCHEMA(configs[name]['sequence'])
 from types import SimpleNamespace
 from homeassistant.helpers.llm import ActionTool,ToolInput
 from unittest.mock import AsyncMock
 payload={'status':'not_confirmed','confirmed':False}
 stub=SimpleNamespace(services=SimpleNamespace(async_call=AsyncMock(return_value=payload)))
 tool=object.__new__(ActionTool)
 tool._domain='script';tool._action='garage_auf'
 context=Context()
 result=await tool.async_call(stub,ToolInput('script__garage_auf',{}),SimpleNamespace(context=context))
 assert result.data=={'result':payload}
 stub.services.async_call.assert_awaited_once_with('script','garage_auf',{},context=context,blocking=True,return_response=True)
 print('PASS: native ActionTool forwards blocking response unchanged; all HA calls stubbed')
 print('PASS: native HA script engine; 12 state cases; duplicate/opposite blocked; service error propagated; wrapper schemas valid; no network or hardware')
 await hass.async_stop()
asyncio.run(main())
