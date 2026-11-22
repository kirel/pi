#!/usr/bin/env python3
"""Read-only runtime verification; consumes the host-local token over a private pipe."""
import subprocess


PROBE = r'''
import asyncio, hashlib, json, re, sys
from urllib.parse import urljoin
import aiohttp

async def main():
    token = sys.stdin.read().strip()
    base = 'http://127.0.0.1:8123'
    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=20),
        cookie_jar=aiohttp.CookieJar(unsafe=True),
    ) as client:
        async with client.ws_connect(base + '/api/websocket') as ws:
            await ws.receive_json()
            await ws.send_json({'type': 'auth', 'access_token': token})
            assert (await ws.receive_json())['type'] == 'auth_ok'
            await ws.send_json({'id': 1, 'type': 'get_panels'})
            panel = (await ws.receive_json())['result']['tessera']
            assert panel['require_admin'] is True
            print(json.dumps({'panel': {k: panel.get(k) for k in
                ('title', 'icon', 'url_path', 'require_admin')}}))
            await ws.send_json({'id': 2, 'type': 'ha-ingress/session'})
            session = (await ws.receive_json())['result']['session']

        def find_token(data):
            if isinstance(data, dict):
                if 'token' in data:
                    return data['token']
                for value in data.values():
                    found = find_token(value)
                    if found:
                        return found
            return None

        panel_token = find_token(panel['config'])
        if isinstance(panel_token, dict):
            panel_token = panel_token['value']
        assert panel_token
        client.cookie_jar.update_cookies({'ha_ingress_session': session})
        async with client.get(base + '/api/ingress/' + panel_token + '/') as response:
            html = await response.read()
            path = response.url.path
            assert response.status == 200 and path == '/api/ingress/tessera/'
            print(json.dumps({'authenticated_ingress': path, 'status': response.status,
                              'html_bytes': len(html)}))
        async with client.get('http://127.0.0.1:8099/') as response:
            direct = await response.read()
            assert response.status == 200 and direct == html
        asset = re.search(rb'<script[^>]+src="([^"]+)"', html)
        assert asset, 'Tessera application script missing'
        asset = asset[1].decode()
        proxy_asset = urljoin(base + path, asset)
        assert proxy_asset.startswith(base + path), 'Asset escaped ingress'
        async with client.get(proxy_asset) as response:
            content = await response.read()
            assert response.status == 200 and len(content) > 10000
        async with client.get(urljoin('http://127.0.0.1:8099/', asset)) as response:
            assert response.status == 200 and await response.read() == content
        print(json.dumps({'asset_path': proxy_asset.removeprefix(base), 'status': 200,
                          'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest(),
                          'html_and_asset_match_direct_tessera': True}))
        async with client.get(base + '/api/config',
                headers={'Authorization': 'Bearer ' + token}) as response:
            config = await response.json()
            assert response.status == 200 and config['state'] == 'RUNNING'
            print(json.dumps({'ha_status': response.status, 'state': config['state'],
                              'version': config['version']}))

asyncio.run(main())
'''


if __name__ == '__main__':
    import shlex
    command = ('cat /opt/tessera/ha_token | docker exec -i homeassistant python3 -u -c '
               + shlex.quote(PROBE))
    result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
                             'root@192.168.50.5', command], capture_output=True, text=True,
                            timeout=90)
    print(result.stdout, end='')
    if result.returncode:
        # Tracebacks and request URLs can contain ephemeral ingress credentials.
        print('Verification failed; exception details suppressed to protect credentials.')
    raise SystemExit(result.returncode)
