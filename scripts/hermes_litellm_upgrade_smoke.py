"""Run via stdin inside Hausfee, with its native config and secret scope.

No credentials, tool contents or session IDs are emitted. No client restart or
chat/session mutation. Each probe owns and closes its fresh native connection.
"""
import asyncio
import json
import logging
from pathlib import Path
import sys
import os
from collections import Counter

logging.disable(logging.CRITICAL)
from hermes_agent.compat import install
install()
from tools.mcp.manager import _owner_secret_mapping, _connect_server
from agent.secret_scope import set_secret_scope
from tools.mcp.transport import _load_mcp_config

set_secret_scope(_owner_secret_mapping(Path('/opt/data')), profile_home='/opt/data')
config = _load_mcp_config()
name = sys.argv[1]
assert name in ('litellm_local', 'litellm')


async def main():
    server = None
    stage = 'initialize'
    tool_count = None
    try:
        server = await asyncio.wait_for(_connect_server(name, config[name]), 120)
        assert server.session is not None
        stage = 'tools/list'
        tools, cursor = [], None
        for _ in range(50):
            page = await server.session.list_tools(**({'cursor': cursor} if cursor else {}))
            tools.extend(page.tools)
            cursor = getattr(page, 'next_cursor', None)
            if not cursor:
                break
        assert not cursor
        tool_count = len(tools)
        names = sorted(t.name for t in tools)
        counts = dict(sorted(Counter(n.split('-', 1)[0] for n in names).items()))
        catalog = Path('/tmp/litellm-upgrade-' + name + '-catalog.json')
        comparison = {}
        if '--snapshot' in sys.argv:
            fd = os.open(catalog, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
            with os.fdopen(fd, 'w') as stream:
                json.dump(names, stream)
        if '--compare' in sys.argv:
            before = set(json.loads(catalog.read_text()))
            comparison = {'exact_catalog_match': before == set(names),
                          'added_count': len(set(names) - before),
                          'removed_count': len(before - set(names))}
        print(json.dumps({'server': name, 'catalog_counts': counts, **comparison}), flush=True)
        stage = 'read_tool_present'
        tool_name = 'immich-get_server_version' if name == 'litellm_local' else 'fetch-fetch'
        assert any(t.name == tool_name for t in tools)
        args = {} if name == 'litellm_local' else {'url': 'https://example.com/', 'max_length': 64}
        stage = 'tools/call'
        result = await asyncio.wait_for(server.session.call_tool(tool_name, args), 60)
        stage = 'read_result'
        assert not getattr(result, 'is_error', getattr(result, 'isError', False))
        assert result.content
        print(json.dumps({'server': name, 'initialized': True, 'all_pages': True,
                          'tools': len(tools), 'diyfpv_tools': sum(t.name.startswith('diyfpv-') for t in tools),
                          'read_tool': tool_name, 'read_ok': True}), flush=True)
        stage = 'catalog_comparison'
        assert comparison.get('exact_catalog_match', True)
    except Exception as error:
        print(json.dumps({'server': name, 'passed': False, 'error_type': type(error).__name__,
                          'stage': stage, 'tools': tool_count}), flush=True)
        raise SystemExit(1)
    finally:
        if server:
            await server.shutdown()


asyncio.run(main())
