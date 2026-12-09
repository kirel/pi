#!/usr/bin/env python3
"""Reconcile only declared LiteLLM grant fields, without rotating keys or restarting services."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

import yaml


def normalized(value):
    if isinstance(value, list):
        return sorted(normalized(v) for v in value)
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items()}
    return value


def changed_fields(current, wanted, server_ids=None):
    server_ids = server_ids or {}
    changes = {}
    for field, value in wanted.items():
        if field == 'object_permission':
            existing = copy.deepcopy(current.get(field) or {})
            value = copy.deepcopy(value or {})
            # LiteLLM persists tool restrictions using either names or stable server IDs.
            for permission in (existing, value):
                if 'mcp_tool_permissions' in permission:
                    permission['mcp_tool_permissions'] = {
                        server_ids.get(k, k): v for k, v in (permission['mcp_tool_permissions'] or {}).items()}
            different = {k: v for k, v in value.items()
                         if k != 'id' and normalized((existing.get(k) or type(v)()) if isinstance(v, (list, dict)) else existing.get(k)) != normalized(v)}
            if different:
                changes[field] = {**existing, **different}
        elif normalized(current.get(field)) != normalized(value):
            changes[field] = value
    return changes


def deletion_candidates(wanted, existing, managed):
    result = {}
    for alias, expected_team in wanted.items():
        matches = [k for k in existing if k.get('key_alias') == alias]
        if alias in managed:
            raise RuntimeError('Cannot delete a managed active client')
        if not matches:
            continue
        if len(matches) != 1 or matches[0].get('team_id') != expected_team:
            raise RuntimeError('Deleted client identity mismatch')
        result[alias] = matches[0]['token']
    return result


MODEL_SENTINELS = {'all-team-models', 'all-proxy-models'}


def for_catalog(manifest, catalog, model_catalog=None):
    """Absent servers/models have no tools or routes to authorize on this gateway."""
    result = copy.deepcopy(manifest)
    groups = {g for server in catalog.values() for g in server.get('access_groups', [])}
    allowed_models = (set(model_catalog) | MODEL_SENTINELS) if model_catalog is not None else None
    for collection in ('keys', 'teams'):
        for name, desired in result[collection].items():
            if allowed_models is not None and desired.get('models'):
                present_models = [m for m in desired['models'] if m in allowed_models]
                if not present_models:
                    raise RuntimeError('Model catalog projection emptied restricted grant: ' + name)
                desired['models'] = present_models
            permission = desired.get('object_permission', {})
            if 'mcp_access_groups' in permission:
                permission['mcp_access_groups'] = [g for g in permission['mcp_access_groups'] if g in groups]
            for field in ('mcp_servers', 'mcp_tool_permissions'):
                if field not in permission:
                    continue
                present = ([s for s in permission[field] if s in catalog] if field == 'mcp_servers' else
                           {s: tools for s, tools in permission[field].items() if s in catalog})
                # An explicitly empty declaration is a revocation. Restrictions that only
                # name servers absent from this gateway have nothing to enforce here.
                if present or field == 'mcp_servers' or not permission[field]:
                    permission[field] = present
                else:
                    permission.pop(field)
    return result


diagnostic = {}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', choices=['local', 'remote'], required=True)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--config-root', type=Path)
    parser.add_argument('--restore', type=Path)
    args = parser.parse_args()
    local = args.site == 'local'
    root = args.config_root or Path('/home/nuc/config/litellm' if local else '/opt/litellm-remote')
    url = 'http://127.0.0.1:4000' if local else 'https://litellm-remote.kirelabs.org'
    container = 'litellm-proxy-container' if local else 'litellm-remote-proxy-1'
    config = yaml.safe_load((root / 'config.yaml').read_text())
    env = dict(v.split('=', 1) for v in json.loads(subprocess.check_output(
        ['docker', 'inspect', container]))[0]['Config']['Env'])
    master = config.get('general_settings', {}).get('master_key') or env['LITELLM_MASTER_KEY']
    if master.startswith('os.environ/'):
        master = env[master.split('/', 1)[1]]

    def api(path, body=None):
        request = urllib.request.Request(url + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers={'Authorization': 'Bearer ' + master, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    def keys():
        result = api('/key/list?return_full_object=true&size=100')
        if len(result['keys']) >= 100 or result.get('total_count', 0) > 100:
            raise RuntimeError('Key pagination requires review')
        return result['keys']

    def current(kind, name):
        if kind == 'team':
            return api('/team/info?team_id=' + urllib.parse.quote(name))['team_info']
        matches = [k for k in keys() if k.get('key_alias') == name]
        if len(matches) != 1:
            raise RuntimeError('Expected exactly one existing managed key')
        return matches[0]

    if args.restore:
        if not args.apply or args.restore.resolve().parent != root.resolve():
            raise RuntimeError('Restore needs --apply and a private backup in the gateway directory')
        changes = json.loads(args.restore.read_text())
        for change in reversed(changes):
            api('/' + change['kind'] + '/update', {**change['identity'], **change['before']})
        for change in changes:
            if changed_fields(current(change['kind'], change['name']), change['before']):
                raise RuntimeError('Restore verification failed')
        print(json.dumps({'restored': True, 'objects': len(changes)}))
        return

    live_models = ({m['model_name'] for m in api('/model/info').get('data', []) if m.get('model_name')} |
                   {m['model_name'] for m in config.get('model_list', []) if m.get('model_name')} |
                   set((config.get('router_settings') or {}).get('model_group_alias', {})))
    manifest = for_catalog(json.load(sys.stdin), config.get('mcp_servers', {}), live_models)
    for alias, expected_team in manifest.get('retired_clients', {}).items():
        matches = [k for k in keys() if k.get('key_alias') == alias]
        if not matches:
            continue
        if len(matches) != 1 or matches[0].get('team_id') != expected_team or alias in manifest['keys']:
            raise RuntimeError('Retired client identity mismatch')
        manifest['keys'][alias] = {'blocked': True}
    deletions = deletion_candidates(manifest.get('absent_clients', {}), keys(), manifest['keys'])
    server_ids = manifest.get('server_ids', {})
    changes = []
    for kind in ('team', 'key'):
        for name, wanted in manifest[kind + 's'].items():
            before = current(kind, name)
            fields = changed_fields(before, wanted, server_ids)
            if not fields:
                continue
            identity = {'team_id': name} if kind == 'team' else {'key': before['token']}
            changes.append({'kind': kind, 'name': name, 'identity': identity, 'after': fields,
                            'before': {f: copy.deepcopy(before.get(f)) for f in fields}})
    report = {'changed': bool(changes or deletions), 'deletions': list(deletions), 'site': args.site, 'applied': False,
              'changes': [{'kind': c['kind'], 'name': c['name'],
                           'fields': list(c['after'])} for c in changes],
              'unmanaged_clients': sorted(k.get('key_alias') or '(unnamed)' for k in keys()
                                          if k.get('key_alias') not in manifest['keys'] and k.get('key_alias') not in deletions)}
    if changes and args.apply:
        fd, backup = tempfile.mkstemp(prefix='access-before-', suffix='.json', dir=root)
        with os.fdopen(fd, 'w') as output:
            json.dump(changes, output)
        report['backup'] = backup
        applied = []
        try:
            for change in changes:
                # Refuse a concurrent change to any field this migration owns.
                diagnostic.update(stage='concurrent_check', object=change['name'])
                now = current(change['kind'], change['name'])
                if changed_fields(now, change['before'], server_ids):
                    raise RuntimeError('Concurrent grant change')
                applied.append(change)
                diagnostic.update(stage='update')
                api('/' + change['kind'] + '/update', {**change['identity'], **change['after']})
            for change in changes:
                diagnostic.update(stage='readback', object=change['name'])
                differences = changed_fields(current(change['kind'], change['name']), change['after'], server_ids)
                if differences:
                    diagnostic['fields'] = list(differences)
                    if 'object_permission' in differences:
                        actual = current(change['kind'], change['name']).get('object_permission') or {}
                        desired = change['after']['object_permission']
                        diagnostic['permission_fields'] = [k for k in desired if k != 'id' and normalized(actual.get(k)) != normalized(desired[k])]
                    raise RuntimeError('Grant readback differs')
        except Exception as error:
            diagnostic.update(cause=type(error).__name__, status=getattr(error, 'code', None))
            if hasattr(error, 'read'):
                body = error.read().decode(errors='replace').lower()
                diagnostic['markers'] = [m for m in ['model', 'team', 'mcp', 'group', 'tool', 'permission', 'allowed', 'recipes', 'todoist'] if m in body]
            for change in reversed(applied):
                api('/' + change['kind'] + '/update', {**change['identity'], **change['before']})
            raise RuntimeError('Grant update failed; rollback attempted') from None
        report['applied'] = True
    if deletions and args.apply:
        # Explicitly authorized permanent deletion, after all grant updates verified.
        fresh = deletion_candidates(manifest['absent_clients'], keys(), manifest['keys'])
        if fresh != deletions:
            raise RuntimeError('Concurrent deletion target change')
        for alias, token in deletions.items():
            api('/key/delete', {'keys': [token]})
        if deletion_candidates(manifest['absent_clients'], keys(), manifest['keys']):
            raise RuntimeError('Deleted key still present')
        report['applied'] = True
    print(json.dumps(report))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Never serialize request/response bodies or exception strings containing credentials.
        print(json.dumps({'error': type(error).__name__, 'status': getattr(error, 'code', None), 'diagnostic': diagnostic}))
        sys.exit(1)
