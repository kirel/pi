"""Retain the old LAN backend for rollback, but keep normal Compose startup from running it."""
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import yaml


def retire(compose, config, dns):
    if 'hamcp' in config.get('mcp_servers', {}):
        raise ValueError('HA MCP still registered on this gateway')
    result = copy.deepcopy(compose)
    service = result['services']['ha-mcp']
    if service.get('ports'):
        raise ValueError('Published HA MCP port requires consumer review')
    for name, definition in result['services'].items():
        if name != 'proxy' and 'ha-mcp' in definition.get('depends_on', {}):
            raise ValueError('Another declared HA MCP consumer exists')
    service['profiles'] = ['retired-lan']
    result['services']['proxy'].get('depends_on', {}).pop('ha-mcp', None)
    # Preserve every other override byte-for-byte, including Compose's !override tags.
    updated_dns = re.sub(r'(?m)^  ha-mcp:\n(?:(?!^  [A-Za-z0-9_-]+:).*(?:\n|$))*', '', dns)
    return result, updated_dns


if __name__ == '__main__':
    root = Path('/opt/litellm-remote')
    original = (root / 'compose.json').read_bytes()
    original_dns = (root / 'dns.override.yml').read_bytes()
    compose = json.loads(original)
    config = yaml.safe_load((root / 'config.yaml').read_bytes())
    desired, dns = retire(compose, config, original_dns.decode())
    info = json.loads(subprocess.check_output(['docker', 'inspect', 'litellm-remote-ha-mcp-1']))[0]
    if info['NetworkSettings']['Ports']:
        raise ValueError('Runtime HA MCP port requires consumer review')
    changed = desired != compose or dns.encode() != original_dns
    backup = None
    if changed:
        backup = Path(tempfile.mkdtemp(prefix='20261031-remote-ha-mcp-retired-', dir='/var/backups'))
        for name, value in [('compose.json', original), ('dns.override.yml', original_dns),
                            ('runtime.json', json.dumps({'id': info['Id'], 'image': info['Image']}).encode())]:
            path = backup / name
            path.write_bytes(value)
            path.chmod(0o600)
        candidates = []
        try:
            for name, value in [('compose.json', json.dumps(desired, indent=2).encode()),
                                ('dns.override.yml', dns.encode())]:
                fd, candidate = tempfile.mkstemp(prefix='.retire-', dir=root)
                with os.fdopen(fd, 'wb') as output:
                    output.write(value)
                candidates.append((Path(candidate), root / name))
            subprocess.run(['docker', 'compose', '-f', str(candidates[0][0]), '-f', str(candidates[1][0]),
                            'config', '--quiet'], check=True, capture_output=True)
            if (root / 'compose.json').read_bytes() != original or (root / 'dns.override.yml').read_bytes() != original_dns:
                raise RuntimeError('Concurrent Compose edit')
            for candidate, target in candidates:
                metadata = target.stat()
                os.chown(candidate, metadata.st_uid, metadata.st_gid)
                os.chmod(candidate, metadata.st_mode & 0o777)
                os.replace(candidate, target)
        finally:
            for candidate, _ in candidates:
                candidate.unlink(missing_ok=True)
    running = info['State']['Running']
    if running:
        subprocess.run(['docker', 'stop', 'litellm-remote-ha-mcp-1'], check=True, capture_output=True)
    after = json.loads(subprocess.check_output(['docker', 'inspect', 'litellm-remote-ha-mcp-1']))[0]
    assert not after['State']['Running'] and after['Id'] == info['Id'] and after['Image'] == info['Image']
    print(json.dumps({'changed': changed or running, 'backup': str(backup) if backup else None,
                      'ha_mcp_stopped': True, 'container_and_image_retained': True}))
