#!/usr/bin/env python3
"""Reconcile public MCP routing while retaining destination credentials and IDs."""
import argparse
import copy
import json
import os
from pathlib import Path
import tempfile

import yaml


PUBLIC_FIELDS = {'url', 'transport', 'command', 'args', 'access_groups',
                 'timeout', 'connect_timeout'}


def reconcile(config, manifest, owners, site='all', approved_removals=(), retained_servers=()):
    if site not in ('all', 'local', 'remote') or set(manifest) != set(owners):
        raise ValueError('Invalid site or incomplete ownership')
    if set(owners.values()) - {'local', 'remote'}:
        raise ValueError('Invalid owner')
    existing = config.get('mcp_servers', {})
    if set(retained_servers) - set(manifest):
        raise ValueError('Retained servers must exist in the central catalog')
    selected = {name for name in manifest
                if site == 'all' or owners[name] == site or name in retained_servers}
    if set(existing) - set(manifest) or selected - set(existing):
        raise ValueError('Unknown or new servers require separate identity review')
    removed = set(existing) - selected
    if removed - set(approved_removals) or set(approved_removals) - (set(manifest) - selected):
        raise ValueError('Removal must exactly match reviewed consumer closure')
    result = copy.deepcopy(config)
    changes = {}
    for name in sorted(selected):
        public = manifest[name]
        if set(public) - PUBLIC_FIELDS:
            raise ValueError('Manifest contains non-public fields')
        current = result['mcp_servers'][name]
        fields = []
        for field, value in public.items():
            if current.get(field) != value:
                current[field] = copy.deepcopy(value)
                fields.append(field)
        if fields:
            changes[name] = fields
    for name in removed:
        del result['mcp_servers'][name]
    return result, {'changed_fields': changes, 'removed': sorted(removed)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    payload = json.load(__import__('sys').stdin)
    path = Path(args.config)
    original = path.read_bytes()
    config = yaml.safe_load(original)
    result, plan = reconcile(config, **payload)
    changed = result != config
    if changed and args.apply:
        rendered = yaml.safe_dump(result, sort_keys=False).encode()
        assert yaml.safe_load(rendered) == result
        metadata = path.stat()
        fd, backup = tempfile.mkstemp(prefix='config.before-mcp-catalog-', suffix='.yaml', dir=path.parent)
        with os.fdopen(fd, 'wb') as output:
            output.write(original)
        fd, temporary = tempfile.mkstemp(prefix='.mcp-catalog-', dir=path.parent)
        try:
            with os.fdopen(fd, 'wb') as output:
                os.fchmod(output.fileno(), metadata.st_mode & 0o777)
                os.fchown(output.fileno(), metadata.st_uid, metadata.st_gid)
                output.write(rendered)
                output.flush()
                os.fsync(output.fileno())
            if path.read_bytes() != original:
                raise RuntimeError('Concurrent destination edit')
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        plan['backup'] = backup
    print(json.dumps({'changed': changed, 'applied': changed and args.apply, **plan}))


if __name__ == '__main__':
    main()
