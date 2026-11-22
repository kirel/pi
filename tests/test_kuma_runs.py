import importlib.util
import unittest
import tempfile
import sqlite3
import json
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

spec = importlib.util.spec_from_file_location('kuma_runs', Path(__file__).parents[1] / 'roles/hermes_monitoring/files/kuma_runs.py')
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)


class Events(unittest.TestCase):
    def test_source_is_part_of_identity(self):
        self.assertNotEqual(k.event_input({'monitor_name':'x','source':'home'}),
                            k.event_input({'monitor_name':'x','source':'dashserv'}))

    def test_rejects_invalid_event(self):
        for event in ([], {}, {'monitor_name':'x','message':{'secret':'x'}}):
            with self.assertRaises(ValueError): k.event_input(event)

    def test_drops_untrusted_extra_fields(self):
        self.assertNotIn('authorization', k.event_input({'monitor_name':'x','authorization':'secret'}))


    def test_topic_reset_and_missing_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'state.db'
            cfg = {'state_db':str(path),'session_scope':'scope','session_key':'topic'}
            with sqlite3.connect(path) as db:
                db.execute('CREATE TABLE gateway_routing(scope, session_key, entry_json)')
            with self.assertRaises(RuntimeError): k.topic_session(cfg)
            for session in ['before-reset','after-reset']:
                with sqlite3.connect(path) as db:
                    db.execute('DELETE FROM gateway_routing')
                    db.execute('INSERT INTO gateway_routing VALUES (?,?,?)',
                               ('scope','topic',json.dumps({'session_id':session})))
                self.assertEqual(k.topic_session(cfg),session)


class Ingress(unittest.IsolatedAsyncioTestCase):
    async def test_run_uses_shared_session_and_delivers_result(self):
        seen = []
        async def start(request):
            self.assertNotIn('X-Hermes-Session-Key', request.headers)
            seen.append(await request.json())
            return k.web.json_response({'run_id':'test-run'})
        async def status(request):
            return k.web.json_response({'status':'completed','output':'Recovered'})
        async def deliver(request):
            seen.append(await request.json())
            return k.web.json_response({'status':'delivered'})
        backend = k.web.Application()
        backend.router.add_post('/v1/runs',start)
        backend.router.add_get('/v1/runs/test-run',status)
        backend.router.add_post('/delivery',deliver)
        async with TestServer(backend) as server:
            base = str(server.make_url('')).rstrip('/')
            app = k.create_app({'api_key':'test','webhook_secret':'test',
                                'api_url':base,'delivery_url':base+'/delivery','prompt':'Read only'})
            with patch.object(k, 'topic_session', return_value='topic-session'):
                await k.process(app,'event')
        self.assertEqual(seen,[{'session_id':'topic-session','input':'Read only\n\nevent'},{'response':'Recovered'}])

    async def test_auth_and_dispatch(self):
        calls = []
        async def process(app, text): calls.append(text)
        async with TestClient(TestServer(k.create_app({'webhook_secret':'test'}))) as c:
            r = await c.post('/webhooks/uptime-kuma', json={'monitor_name':'x'})
            self.assertEqual(r.status,401)
            with patch.object(k,'process',process):
                r = await c.post('/webhooks/uptime-kuma', headers={'X-Gitlab-Token':'test'}, json={'monitor_name':'x'})
                self.assertEqual(r.status,202)
                await k.asyncio.sleep(0)
            self.assertEqual(len(calls),1)

if __name__ == '__main__': unittest.main()
