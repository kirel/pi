#!/usr/bin/env python3
"""Recreate existing n8n with only its DNS list changed and its exact image retained."""
import argparse
import copy
import datetime
import http.client
import json
import os
import pathlib
import socket
import subprocess

class DockerConnection(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect('/var/run/docker.sock')

def api(method, path, body=None):
    c = DockerConnection('localhost', timeout=150)
    c.request(method, path, json.dumps(body) if body is not None else None,
              {'Content-Type': 'application/json'})
    r = c.getresponse()
    data = r.read()
    if r.status >= 300:
        raise RuntimeError(f'Docker API {method} {path.split("?")[0]} HTTP {r.status}')
    return json.loads(data) if data else None

p = argparse.ArgumentParser()
p.add_argument('--dns', action='append', required=True)
p.add_argument('--apply', action='store_true')
a = p.parse_args()
old = api('GET', '/containers/n8n/json')
print('DNS-only plan:', old['HostConfig']['Dns'], '->', a.dns, 'image', old['Image'])
if old['HostConfig']['Dns'] == a.dns:
    print('Already converged')
    raise SystemExit(0)
if not a.apply:
    raise SystemExit(0)
assert old['State']['Running'] and not old['State']['Paused']
# Existing full-state backup includes SQLite/WAL, encryption configuration, packages,
# uploaded files and CA; integrity checking operates only on the isolated copy.
subprocess.run(['/usr/local/sbin/n8n-backup'], check=True)
stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
backup = pathlib.Path('/var/backups') / ('n8n-dns-' + stamp)
backup.mkdir(mode=0o700)
os.umask(0o077)
(backup / 'container.json').write_text(json.dumps(old))
body = copy.deepcopy(old['Config'])
body['Image'] = old['Image']
body['HostConfig'] = copy.deepcopy(old['HostConfig'])
body['HostConfig']['Dns'] = a.dns
body['NetworkingConfig'] = {'EndpointsConfig': {}}
for network, endpoint in old['NetworkSettings']['Networks'].items():
    ep = {'IPAMConfig': endpoint.get('IPAMConfig')}
    if endpoint.get('Aliases'):
        ep['Aliases'] = [v for v in endpoint['Aliases'] if v not in (old['Id'], old['Id'][:12])]
    body['NetworkingConfig']['EndpointsConfig'][network] = ep
old_name = 'n8n-before-dns-' + stamp.lower()
(backup / 'old-container-name').write_text(old_name + '\n')
api('POST', '/containers/n8n/stop?t=120')
api('POST', '/containers/n8n/rename?name=' + old_name)
try:
    api('POST', '/containers/create?name=n8n', body)
    api('POST', '/containers/n8n/start')
except Exception:
    subprocess.run(['docker', 'rm', '-f', 'n8n'], capture_output=True)
    api('POST', '/containers/' + old_name + '/rename?name=n8n')
    api('POST', '/containers/n8n/start')
    raise
print('Applied; retained rollback container', old_name, 'private backup', backup)
