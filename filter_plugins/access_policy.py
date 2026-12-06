"""Resolve the central access policy; login identities never grant client capabilities."""
from ansible.errors import AnsibleFilterError


def validate(policy):
    clients, caps = policy['clients'], policy['capabilities']
    login = policy['login']
    if (set(policy.get('retired_clients', {})) | set(policy.get('absent_clients', {}))) & set(clients):
        raise AnsibleFilterError('A client cannot be active and retired')
    for name, group in policy['client_groups'].items():
        if set(group['members']) - set(clients):
            raise AnsibleFilterError('Unknown client in group ' + name)
        if set(group['capabilities']) - set(caps):
            raise AnsibleFilterError('Unknown capability in group ' + name)
    for name, members in login['groups'].items():
        if set(members) - set(login['identities']):
            raise AnsibleFilterError('Unknown login identity in group ' + name)
    for alias, identity in login['oauth_bindings'].items():
        if alias not in clients or identity not in login['identities']:
            raise AnsibleFilterError('Unknown OAuth client or identity')
    for team, names in policy.get('team_capabilities', {}).items():
        if set(names) - set(caps):
            raise AnsibleFilterError('Unknown capability in team ' + team)
    for service, groups in login['service_groups'].items():
        if set(groups) - set(login['groups']):
            raise AnsibleFilterError('Unknown login group for service ' + service)
    return policy


def access_grants(policy, client):
    validate(policy)
    if client.startswith('team:'):
        names = policy['team_capabilities'][client[5:]]
    else:
        if client not in policy['clients']:
            raise AnsibleFilterError('Unknown access client: ' + client)
        names = [cap for group in policy['client_groups'].values() if client in group['members']
                 for cap in group['capabilities']]
    result = {'models': [], 'mcp_access_groups': [], 'mcp_tool_permissions': {}}
    for name in dict.fromkeys(names):
        cap = policy['capabilities'][name]
        if cap.get('mcp_servers'):
            result['mcp_access_groups'].append(name)
        result['models'].extend(cap.get('models', []))
        for server, tools in cap.get('tool_permissions', {}).items():
            current = result['mcp_tool_permissions'].get(server)
            if current is not None and set(current) != set(tools):
                raise AnsibleFilterError('Conflicting tool restrictions for ' + server)
            result['mcp_tool_permissions'][server] = tools
    result['models'] = list(dict.fromkeys(result['models']))
    return result


def access_users(policy, group):
    validate(policy)
    return {name: policy['login']['identities'][name]
            for name in policy['login']['groups'][group]}


def access_bindings(policy, group):
    members = access_users(policy, group)
    return {alias: {'username': identity, 'team_id': policy['clients'][alias]['team_id']}
            for alias, identity in policy['login']['oauth_bindings'].items() if identity in members}


def access_server_groups(policy, server):
    validate(policy)
    result = [name for name, cap in policy['capabilities'].items()
              if cap.get('mcp_servers') and
              (server in cap['mcp_servers'] or
               (cap.get('include_shared_servers', True) and server in policy['shared_mcp_servers']))]
    if not result:
        raise AnsibleFilterError('MCP server has no declared capability: ' + server)
    return result


def access_selection(policy, client, owners, site):
    grants = access_grants(policy, client)
    include_shared = any(policy['capabilities'][name].get('include_shared_servers', True)
                         for name in grants['mcp_access_groups'])
    servers = list(policy['shared_mcp_servers']) if include_shared else []
    for cap in grants['mcp_access_groups']:
        servers.extend(policy['capabilities'][cap]['mcp_servers'])
    if set(servers) - set(owners):
        raise AnsibleFilterError('Missing gateway owner for a granted MCP server')
    excluded = policy.get('discovery_exclusions', {}).get(client, [])
    if set(excluded) - set(servers):
        raise AnsibleFilterError('Discovery exclusion is not a granted server')
    return ','.join(s for s in dict.fromkeys(servers) if owners[s] == site and s not in excluded)


def access_manifest(policy, site):
    validate(policy)
    keys, teams = {}, {}
    for alias, binding in policy['clients'].items():
        if site not in binding.get('sites', ['local', 'remote']):
            continue
        grants = access_grants(policy, alias)
        key = {'models': grants['models'], 'team_id': binding['team_id']}
        if 'allowed_routes' in binding:
            key['allowed_routes'] = binding['allowed_routes']
        if binding.get('manage_mcp', True):
            key['object_permission'] = {k: v for k, v in grants.items() if k != 'models'}
        keys[alias] = key
    for team, client in policy['team_clients'].items():
        if not any(k['team_id'] == team for k in keys.values()):
            continue
        grants = access_grants(policy, client)
        permission = {'mcp_access_groups': grants['mcp_access_groups'],
                      'mcp_servers': policy['team_explicit_servers'].get(team, [])}
        if team in policy['teams_with_tool_restrictions']:
            permission['mcp_tool_permissions'] = grants['mcp_tool_permissions']
        teams[team] = {'models': grants['models'], 'object_permission': permission}
    if site == 'remote':
        for alias in policy.get('remote_catalog_clients', []):
            key = keys[alias]
            if key['team_id'] is None:
                key['models'] = []
            else:
                teams[key['team_id']]['models'] = ['all-proxy-models']
                key['models'] = ['all-team-models']
    return {'keys': keys, 'teams': teams, 'server_ids': policy.get('server_ids', {}),
            'retired_clients': policy.get('retired_clients', {}),
            'absent_clients': policy.get('absent_clients', {})}


def access_pocket_payload(policy):
    validate(policy)
    return {'users': policy['login']['identities'], 'groups': policy['login']['groups']}


MODEL_SENTINELS = {'all-team-models', 'all-proxy-models'}


def access_models_for_catalog(models, available):
    if not models:
        return list(models)
    allowed = set(available) | MODEL_SENTINELS
    present = [m for m in models if m in allowed]
    if not present:
        raise AnsibleFilterError('Model catalog projection emptied a restricted model grant')
    return present


def access_clients_for_capability(policy, capability):
    if capability not in policy['capabilities']:
        raise AnsibleFilterError('Unknown access capability: ' + capability)
    return [alias for alias, binding in policy['clients'].items()
            if capability in access_grants(policy, alias)['mcp_access_groups']]


class FilterModule:
    def filters(self):
        return {fn.__name__: fn for fn in (access_grants, access_users, access_bindings,
                                          access_server_groups, access_selection, access_manifest,
                                          access_pocket_payload, access_models_for_catalog,
                                          access_clients_for_capability)}
