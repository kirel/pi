"""Narrow MCP OAuth self-service backport for LiteLLM 1.103.0.

Upstream reference: BerriAI/litellm dff474e450b9f8cf94d3fad508ab6c789528a63e,
proxy/auth/route_checks.py, _SELF_SCOPED_CREDENTIAL_ROUTES.
Remove this backport when the deployed release includes that rule.
"""
from pathlib import Path
import importlib.util

path = Path(importlib.util.find_spec('litellm').origin).parent / 'proxy/auth/route_checks.py'
source = path.read_text()
anchor = '        # Legacy explicit-allow sets (kept for routes that are POST but\n'
assert source.count(anchor) == 1, 'Unexpected LiteLLM route-check layout'
patch = '''        # Backport: own MCP OAuth credentials, never shared server configuration.
        if any(
            method == expected_method
            and RouteChecks.check_route_access(route=route, allowed_routes=(pattern,))
            for expected_method, pattern in (
                ("POST", "/v1/mcp/server/oauth/{server_id}/register"),
                ("POST", "/v1/mcp/server/{server_id}/oauth-user-credential"),
                ("DELETE", "/v1/mcp/server/{server_id}/oauth-user-credential"),
            )
        ):
            return

'''
assert patch not in source, 'Build must start from the unpatched snapshot'
path.write_text(source.replace(anchor, patch + anchor))

from fastapi import HTTPException
from starlette.requests import Request
from litellm.proxy.auth.route_checks import RouteChecks

def allowed(method, route):
    request = Request({'type': 'http', 'method': method, 'path': route, 'headers': []})
    try:
        RouteChecks._check_proxy_admin_viewer_access(
            route, 'proxy_admin_viewer', {}, request)
        return True
    except HTTPException as error:
        assert error.status_code == 403
        return False

assert allowed('POST', '/v1/mcp/server/oauth/example/register')
for method in ('POST', 'DELETE'):
    assert allowed(method, '/v1/mcp/server/example/oauth-user-credential')
for method, route in (
    ('PATCH', '/v1/mcp/server/example/oauth-user-credential'),
    ('PUT', '/v1/mcp/server/example/oauth-user-credential'),
    ('DELETE', '/v1/mcp/server/oauth/example/register'),
    ('POST', '/v1/mcp/server'),
    ('DELETE', '/v1/mcp/server/example'),
    ('POST', '/key/update'),
    ('POST', '/team/permissions_update'),
):
    assert not allowed(method, route), (method, route)
print('MCP OAuth self-service backport: permission checks passed')
