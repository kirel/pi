#!/usr/bin/env python3
"""Narrow existing-container DNS change; preserve image, state and all other settings."""
import argparse
import copy
import datetime
import http.client
import json
import os
import pathlib
import shutil
import socket
import subprocess

class DockerConnection(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect('/var/run/docker.sock')

def api(method, path, body=None):
    connection = DockerConnection('localhost', timeout=40)
    data = json.dumps(body) if body is not None else None
    connection.request(method, path, data, {'Content-Type': 'application/json'})
    response = connection.getresponse()
    result = response.read()
    if response.status >= 300:
        raise RuntimeError(f'Docker API {method} {path.split("?")[0]}: HTTP {response.status}')
    return json.loads(result) if result else None

parser = argparse.ArgumentParser()
parser.add_argument('--apply', action='store_true')
parser.add_argument('--allow-create', action='store_true', help='Allow adding a previously absent CNAME')
parser.add_argument('--domain', required=True)
parser.add_argument('--target', required=True)
parser.add_argument('--additional-record', action='append', default=[], help='domain,target')
parser.add_argument('--host-record', action='append', default=[], help='hostname,address')
args = parser.parse_args()
old = api('GET', '/containers/pihole/json')
config = copy.deepcopy(old['Config'])
name = 'FTLCONF_dns_cnameRecords'
index = next(i for i, entry in enumerate(config['Env']) if entry.startswith(name + '='))
entries = config['Env'][index].split('=', 1)[1].split(';')
records = [(args.domain, args.target)] + [tuple(v.split(',', 1)) for v in args.additional_record]
for domain, target in records:
    matching = [i for i, entry in enumerate(entries) if entry.split(',')[0] == domain]
    assert len(matching) <= 1, 'Duplicate service CNAME'
    if not matching:
        assert args.allow_create, 'Expected exactly one existing service CNAME'
        entries.append(domain + ',' + target)
        print(f'DNS-only plan: add {domain} -> {target}; same image {old["Image"]}')
        continue
    previous = entries[matching[0]]
    updated = domain + ',' + target
    print(f'DNS-only plan: {previous} -> {updated}; same image {old["Image"]}')
    entries[matching[0]] = updated
config['Env'][index] = name + '=' + ';'.join(entries)
if args.host_record:
    host_index = next(i for i, entry in enumerate(config['Env']) if entry.startswith('FTLCONF_dns_hosts='))
    hosts = config['Env'][host_index].split('=', 1)[1].split(';')
    for record in args.host_record:
        hostname, address = record.split(',', 1)
        matching = [i for i, entry in enumerate(hosts) if hostname in entry.split()[1:]]
        assert len(matching) <= 1, 'Duplicate host entry'
        replacement = address + ' ' + hostname
        if matching:
            hosts[matching[0]] = replacement
        else:
            hosts.append(replacement)
        print('Host record:', hostname, '->', address)
    config['Env'][host_index] = 'FTLCONF_dns_hosts=' + ';'.join(hosts)
if config['Env'] == old['Config']['Env']:
    print('Already converged')
    raise SystemExit(0)
if not args.apply:
    raise SystemExit(0)
config['Image'] = old['Image']
config['HostConfig'] = old['HostConfig']
config['NetworkingConfig'] = {'EndpointsConfig': {}}
for network, endpoint in old['NetworkSettings']['Networks'].items():
    config['NetworkingConfig']['EndpointsConfig'][network] = {
        'IPAMConfig': endpoint.get('IPAMConfig'),
        'Aliases': [a for a in (endpoint.get('Aliases') or []) if a not in (old['Id'], old['Id'][:12])],
    }
stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
backup = pathlib.Path('/var/backups') / ('pihole-n8n-dns-' + stamp)
backup.mkdir(mode=0o700)
os.umask(0o077)
(backup / 'container.json').write_text(json.dumps(old))
old_name = 'pihole-before-n8n-' + stamp.lower()
(backup / 'old-container-name').write_text(old_name + '\n')
api('POST', '/containers/pihole/stop?t=20')
for mount in old['Mounts']:
    if mount['Destination'].rstrip('/') == '/etc/pihole':
        source = pathlib.Path(mount['Source']) / 'pihole.toml'
        if source.exists():
            shutil.copy2(source, backup / 'pihole.toml')
api('POST', '/containers/pihole/rename?name=' + old_name)
try:
    api('POST', '/containers/create?name=pihole', config)
    api('POST', '/containers/pihole/start')
except Exception:
    subprocess.run(['docker', 'rm', '-f', 'pihole'], capture_output=True)
    api('POST', '/containers/' + old_name + '/rename?name=pihole')
    api('POST', '/containers/pihole/start')
    raise
print(f'Applied; rollback container {old_name}; private backup {backup}')
