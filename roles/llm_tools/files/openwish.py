"""Reconcile a local, read-only MCP pilot. Never print HTTP payloads or credentials."""

import json
import os
import sys
import traceback

import requests

cfg = json.load(sys.stdin)
session = requests.Session()
session.trust_env = False
session.headers["Authorization"] = "Bearer " + os.environ["LITELLM_MASTER_KEY"]
base = "http://127.0.0.1:" + str(int(cfg["port"]))
group = "openwish-hermes-read"
server = "openwish"
endpoint = "https://openwish.kirelabs.org/mcp"
servers = "/v1/mcp/server"
groups = "/v1/access_group"
stage = "preflight"


def api(path, method="GET", body=None):
    response = session.request(
        method, base + path, json=body, timeout=15, allow_redirects=False
    )
    if response.status_code not in (200, 201, 202, 204):
        print(method, response.status_code)
        raise RuntimeError
    if method != "DELETE":
        return response.json()


def key():
    matches = api("/key/list?key_alias=hermes&return_full_object=true&size=100")
    (row,) = [k for k in matches["keys"] if k["key_alias"] == cfg["alias"]]
    assert row["user_id"] == cfg["user"] and row["team_id"] == cfg["team"]
    assert not row.get("blocked") and not row.get("expires")
    assert len(row["token"]) == 64
    return row


def lookup_server():
    rows = [
        r
        for r in api(servers)
        if server in (r["server_id"], r["server_name"], r.get("alias"))
        or r.get("url") == endpoint
    ]
    if not rows:
        return None
    (row,) = rows
    assert not row["is_config"] and row["description"] == desired["description"]
    for field in desired:
        if field != "credentials" and row.get(field) != desired[field]:
            print("drift", field)
            raise RuntimeError
    assert (row.get("credentials") or {}).get("scopes") == desired["credentials"][
        "scopes"
    ]
    assert not (row.get("mcp_info") or {}).get("is_public")
    assert not any(
        row.get(k)
        for k in (
            "teams",
            "mcp_access_groups",
            "static_headers",
            "extra_headers",
            "env_vars",
        )
    )
    return row


def lookup_group():
    rows = [
        r
        for r in api(groups)
        if r["access_group_name"] == group
        or server in (r.get("access_mcp_server_ids") or [])
    ]
    if not rows:
        return None
    (row,) = rows
    for field, value in grant.items():
        assert row[field] == value
    assert not any(
        row.get(k)
        for k in (
            "assigned_team_ids",
            "access_agent_ids",
            "access_model_names",
            "access_skill_names",
            "mcp_tool_permissions",
        )
    )
    return row["access_group_id"]


def reconcile():
    global stage
    stage = "server"
    existing = lookup_server()
    stage = "membership"
    gid = lookup_group()
    assert not gid or existing
    assert (key().get("access_group_ids") or []) == ([gid] if gid else [])
    remove = cfg["withdraw"]
    if (remove and not existing) or (not remove and gid):
        print("converged")
        return
    print(
        "change",
        "withdraw" if remove else "register",
        "one local server and one personal key",
    )
    if cfg["check"]:
        return
    if remove:
        if gid:
            api(groups + "/" + gid, "DELETE")
        assert not lookup_group() and not key().get("access_group_ids")
        api(servers + "/" + server, "DELETE")
        assert not lookup_server()
        return
    created = False
    new_group = None
    try:
        if not existing:
            stage = "create server"
            api(servers, "POST", desired)
            created = True
        stage = "verify server"
        assert lookup_server()
        stage = "create personal group"
        new_group = api(groups, "POST", grant)["access_group_id"]
        stage = "verify personal group"
        assert new_group == lookup_group() and key()["access_group_ids"] == [new_group]
    except Exception:
        if new_group:
            api(groups + "/" + new_group, "DELETE")
        if created:
            api(servers + "/" + server, "DELETE")
        raise


try:
    assert __debug__ and cfg["alias"] == "hermes" and cfg["team"] == "hermes-baremetal"
    desired = dict(cfg["server"])
    assert desired.pop("managed_by_api") is True
    assert desired == dict(
        url=endpoint,
        transport="http",
        auth_type="oauth2",
        oauth2_flow="authorization_code",
        credentials=dict(scopes=["wishlist.items"], upstream_resource=endpoint),
        allowed_tools=["list_wishlists", "list_ideas"],
        allow_all_keys=False,
        available_on_public_internet=False,
        delegate_auth_to_upstream=False,
        oauth_passthrough=False,
        dcr_bridge=False,
    )
    desired.update(
        server_id=server,
        server_name=server,
        description="OpenWish (Ansible local read pilot)",
    )
    grant = dict(
        access_group_name=group,
        access_mcp_server_ids=[server],
        assigned_key_ids=[key()["token"]],
    )
    reconcile()
except Exception as error:
    print(
        stage,
        type(error).__name__,
        traceback.extract_tb(error.__traceback__)[-1].lineno,
    )
    sys.exit(1)
