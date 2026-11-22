"""Kuma -> one Hermes conversation -> existing Telegram delivery webhook."""
import asyncio
import hashlib
import hmac
import json
import logging
import os
import subprocess
import sqlite3

import yaml
from dotenv import dotenv_values
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout, web

LOG = logging.getLogger('kuma-runs')


def api_key():
    """Use the same existing secret source as bare-metal Hermes, without exporting it."""
    home = Path.home() / '.hermes'
    settings = yaml.safe_load((home / 'config.yaml').read_text())
    source = settings.get('secrets', {}).get('onepassword', {})
    env = dotenv_values(home / '.env')
    reference = source.get('env', {}).get('API_SERVER_KEY')
    if source.get('enabled') and reference:
        token_name = source.get('service_account_token_env', 'OP_SERVICE_ACCOUNT_TOKEN')
        child_env = dict(os.environ)
        if env.get(token_name):
            child_env['OP_SERVICE_ACCOUNT_TOKEN'] = env[token_name]
        command = [source.get('binary_path') or 'op', 'read', reference]
        if source.get('account'):
            command += ['--account', source['account']]
        result = subprocess.run(command, env=child_env, capture_output=True, text=True, timeout=30)
        if result.returncode or not result.stdout.strip():
            # Hermes itself can start from its existing secret cache without an op login.
            cached = json.loads((home / 'cache/op_cache.json').read_text())
            return cached['secrets']['API_SERVER_KEY']
        return result.stdout.rstrip('\r\n')
    return env['API_SERVER_KEY']


def event_input(payload):
    if not isinstance(payload, dict):
        raise ValueError('Expected an event object')
    fields = ('source', 'monitor_id', 'monitor_name', 'status', 'time', 'message')
    event = {k: payload.get(k, '') for k in fields}
    if not isinstance(event['monitor_name'], str) or not event['monitor_name']:
        raise ValueError('Missing monitor_name')
    if any(not isinstance(v, (str, int, float)) for v in event.values()):
        raise ValueError('Invalid event field')
    return json.dumps(event, ensure_ascii=False, sort_keys=True)


def topic_session(cfg):
    """Read the canonical gateway routing index afresh, including after /reset."""
    path = Path(cfg['state_db'])
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=5) as db:
        row = db.execute(
            'SELECT entry_json FROM gateway_routing WHERE scope=? AND session_key=?',
            (cfg['session_scope'], cfg['session_key'])).fetchone()
    if not row:
        raise RuntimeError('Homelab topic has no current session')
    entry = json.loads(row[0])
    if not entry.get('session_id') or entry.get('suspended'):
        raise RuntimeError('Homelab topic session is unavailable')
    return entry['session_id']


async def process(app, text):
    cfg = app['config']
    # Serialize alarms; Hermes itself leases the shared session against Telegram turns.
    async with app['lock']:
        headers = {'Authorization': 'Bearer ' + cfg['api_key'],
                   'Idempotency-Key': hashlib.sha256(text.encode()).hexdigest()}
        async with ClientSession(timeout=ClientTimeout(total=30)) as client:
            async with client.post(cfg['api_url'] + '/v1/runs', headers=headers,
                                   json={'session_id': topic_session(cfg),
                                         'input': cfg['prompt'] + '\n\n' + text}) as r:
                r.raise_for_status()
                run_id = (await r.json())['run_id']
            LOG.info('Accepted run %s', run_id)
            async with asyncio.timeout(900):
                while True:
                    async with client.get(cfg['api_url'] + '/v1/runs/' + run_id, headers=headers) as r:
                        r.raise_for_status()
                        result = await r.json()
                    if result['status'] in ('completed', 'failed', 'cancelled'):
                        break
                    await asyncio.sleep(2)
            if result['status'] != 'completed':
                raise RuntimeError('Hermes run did not complete: ' + run_id)
            output = result.get('output', '')
            if output and output.strip() not in ('[SILENT]', 'NO_REPLY'):
                async with client.post(cfg['delivery_url'],
                                       headers={'X-Gitlab-Token': cfg['webhook_secret'],
                                                'X-Request-ID': run_id},
                                       json={'response': output}) as r:
                    r.raise_for_status()
            LOG.info('Finished run %s', run_id)


async def receive(request):
    cfg = request.app['config']
    if not hmac.compare_digest(request.headers.get('X-Gitlab-Token', ''), cfg['webhook_secret']):
        raise web.HTTPUnauthorized()
    try:
        text = event_input(await request.json())
    except (ValueError, TypeError):
        raise web.HTTPBadRequest(text='Invalid Kuma event')
    if len(request.app['pending']) >= 64:
        raise web.HTTPServiceUnavailable(text='Monitoring worker busy')
    task = asyncio.create_task(process(request.app, text))
    request.app['pending'].add(task)
    def done(t):
        request.app['pending'].discard(t)
        if not t.cancelled() and t.exception():
            LOG.error('Alarm processing failed: %s', type(t.exception()).__name__)
    task.add_done_callback(done)
    # shortcut: in-flight work is not spooled; critical Kuma Telegram alerts remain independent.
    return web.json_response({'status': 'accepted'}, status=202)


def create_app(config):
    app = web.Application(client_max_size=32768)
    app['config'], app['lock'], app['pending'] = config, asyncio.Lock(), set()
    app.router.add_post('/webhooks/uptime-kuma', receive)
    return app


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    config = json.loads((Path.home() / '.hermes/kuma-runs.json').read_text())
    config['api_key'] = api_key()
    web.run_app(create_app(config), host='100.82.91.51', port=8645, access_log=None)
