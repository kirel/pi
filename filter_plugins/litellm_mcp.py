"""Select gateway ownership without changing MCP identities or credentials."""
from ansible.errors import AnsibleFilterError


def litellm_mcp_for_site(catalog, owners, site="all", retained=()):
    if site not in ("all", "local", "remote"):
        raise AnsibleFilterError("LiteLLM MCP site must be all, local or remote")
    if set(catalog) != set(owners):
        raise AnsibleFilterError("Every MCP server must have exactly one declared owner")
    if any(owner not in ("local", "remote") for owner in owners.values()):
        raise AnsibleFilterError("MCP owners must be local or remote")
    if set(retained) - set(catalog):
        raise AnsibleFilterError("Retained MCP servers must exist in the central catalog")
    return {name: server for name, server in catalog.items()
            if site == "all" or owners[name] == site or name in retained}


class FilterModule:
    def filters(self):
        return {"litellm_mcp_for_site": litellm_mcp_for_site}
