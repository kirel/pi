"""Native HA engine, isolated instance; all announcement calls are stubs."""
import asyncio,json,sys,datetime
from unittest.mock import patch
from homeassistant.core import HomeAssistant,Context
from homeassistant.helpers.script import Script
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt
async def main():
 c=json.load(open(sys.argv[1]))['script']; hass=HomeAssistant('/tmp/doorbell-offline-unused'); hass.config.time_zone='Europe/Berlin'; dt.set_default_time_zone(dt.get_time_zone('Europe/Berlin'))
 players=['media_player.wohnzimmer','media_player.badezimmer','media_player.picoreplayer'];calls=[]; fail=None
 async def announce(call):
  e=call.data['entity_id']; e=e[0] if isinstance(e,list) else e; calls.append(e)
  if e==fail:raise RuntimeError('isolated test failure')
 hass.services.async_register('music_assistant','play_announcement',announce)
 # Exercise exact production sequence except cooldown; test single mode separately below.
 def make(cooldown=False):
  seq=c['sequence'] if cooldown else c['sequence'][:-1]
  return Script(hass,cv.SCRIPT_SCHEMA(seq),'offline gong','script',script_mode=c['mode'])
 for e in players:hass.states.async_set(e,'idle')
 for time,n in [('07:59:59',0),('08:00:00',3),('18:59:59',3),('19:00:00',0)]:
  calls.clear(); fixed=datetime.datetime.fromisoformat('2026-11-13T'+time).replace(tzinfo=dt.get_time_zone('Europe/Berlin'))
  with patch.object(dt,'now',return_value=fixed):await make().async_run(context=Context())
  assert len(calls)==n,(time,calls)
 fixed=datetime.datetime(2026,11,13,12,tzinfo=dt.get_time_zone('Europe/Berlin'))
 with patch.object(dt,'now',return_value=fixed):
  for e in players:
   for state in ['unknown','unavailable']:
    calls.clear();hass.states.async_set(e,state);await make().async_run(context=Context());assert set(calls)==set(players)-{e};hass.states.async_set(e,'idle')
  for fail in players:
   calls.clear();await make().async_run(context=Context());assert set(calls)==set(players)
  fail=None;calls.clear();script=make(True);task=asyncio.create_task(script.async_run(context=Context()))
  for _ in range(100):
   await asyncio.sleep(0)
   if len(calls)==3:break
  assert len(calls)==3
  assert await script.async_run(context=Context()) is None
  assert len(calls)==3
  await script.async_stop();await task
 print('PASS native HA: 08/19 boundaries, six unavailable/unknown cases, three isolated failures, single mode during cooldown; no live calls')
 await hass.async_stop()
asyncio.run(main())
