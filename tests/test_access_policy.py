import copy
import unittest
from pathlib import Path

import yaml
from ansible.errors import AnsibleFilterError
from filter_plugins.access_policy import (access_grants, access_users, access_bindings,
                                         access_server_groups, access_selection)

ROOT = Path(__file__).resolve().parents[1]


class AccessPolicyTest(unittest.TestCase):
    def setUp(self):
        data = yaml.safe_load((ROOT / 'group_vars/all/access.yml').read_text())
        self.policy = data['access_policy']
        # Model lists are rendered by Ansible; test the authorization graph independently.
        for name, cap in self.policy['capabilities'].items():
            if 'models' in cap:
                cap['models'] = [name]
        self.policy['capabilities']['shopping']['tool_permissions'] = {
            'todoist': data['access_tool_profiles']['shopping']['todoist']}
        self.owners = yaml.safe_load((ROOT / 'roles/llm_tools/defaults/main.yml').read_text())['litellm_mcp_site_owners']

    def test_login_emails_are_only_vault_references(self):
        for name, identity in self.policy['login']['identities'].items():
            self.assertEqual(identity['email'], '{{ vault_access_identity_emails.' + name + ' }}')

    def test_retired_clients_cannot_be_reintroduced_as_active(self):
        self.assertEqual(set(self.policy['retired_clients']), {'Shrimp', 'daniels-productivity-system'})
        self.policy['retired_clients']['hermes'] = 'hermes-baremetal'
        with self.assertRaises(AnsibleFilterError):
            access_grants(self.policy, 'hermes')

    def test_family_is_exact_and_oauth_bindings_do_not_include_personal_service_keys(self):
        self.assertEqual(set(access_users(self.policy, 'family')), {'daniel', 'sabine', 'hausfee'})
        self.assertEqual(set(access_bindings(self.policy, 'family')), {'hermes', 'hermes-sabine', 'hermes-multipurpose'})

    def test_family_has_recipes_and_friends_do_not(self):
        for person in ('hermes', 'hermes-sabine', 'hermes-multipurpose', 'hermes-ailab-local'):
            self.assertIn('recipes', access_grants(self.policy, person)['mcp_access_groups'])
        for person in ('hermes-anna', 'hermes-marian', 'hermes-nele', 'mealie', 'pi-local', 'pi-remote'):
            self.assertNotIn('recipes', access_grants(self.policy, person)['mcp_access_groups'])

    def test_local_mealie_tools_are_exact(self):
        self.assertEqual(set(access_grants(self.policy, 'hermes-ailab-local')['mcp_tool_permissions']['mealie']), {
            'list_recipes', 'get_recipes_by_slug', 'list_organizers_categories',
            'get_organizers_categories_by_item', 'list_organizers_tags', 'get_organizers_tags_by_item',
            'list_households_mealplans', 'list_households_mealplans_today', 'create_households_mealplans',
            'update_households_mealplans_by_item', 'delete_households_mealplans_by_item',
        })
        catalog = yaml.safe_load((ROOT / 'roles/llm_tools/defaults/main.yml').read_text())
        self.assertLessEqual(set(access_grants(self.policy, 'hermes-ailab-local')['mcp_tool_permissions']['mealie']),
                             set(catalog['litellm_mcp_servers']['mealie']['allowed_tools']))

    def test_admin_and_model_scopes_do_not_leak_through_ownership(self):
        self.assertNotIn('home_admin', access_grants(self.policy, 'hermes-multipurpose')['mcp_access_groups'])
        self.assertTrue({'photos', 'notes'} <= set(access_grants(self.policy, 'hermes-multipurpose')['mcp_access_groups']))
        self.assertEqual(access_grants(self.policy, 'mealie')['models'], ['models_mealie'])
        self.assertEqual(access_grants(self.policy, 'pi-local')['mcp_access_groups'], [])

    def test_membership_change_drives_grants_and_discovery(self):
        self.policy['client_groups']['household_agents']['members'].remove('hermes-multipurpose')
        self.policy['discovery_exclusions'].pop('hermes-multipurpose', None)
        self.assertNotIn('recipes', access_grants(self.policy, 'hermes-multipurpose')['mcp_access_groups'])
        self.assertNotIn('mealie', access_selection(self.policy, 'hermes-multipurpose', self.owners, 'local').split(','))

    def test_new_server_in_existing_capability_follows_group_grants(self):
        self.policy['capabilities']['recipes']['mcp_servers'].append('new_recipe_server')
        owners = {**self.owners, 'new_recipe_server': 'local'}
        self.assertEqual(access_server_groups(self.policy, 'new_recipe_server'), ['recipes'])
        self.assertIn('new_recipe_server', access_selection(self.policy, 'hermes-multipurpose', owners, 'local'))
        self.assertNotIn('new_recipe_server', access_selection(self.policy, 'hermes-anna', owners, 'local'))
        self.assertIn('new_recipe_server', access_selection(self.policy, 'hermes-ailab-local', owners, 'local'))

    def test_catalog_has_exact_declared_groups_and_shared_helper(self):
        self.assertEqual(access_server_groups(self.policy, 'mealie'), ['recipes'])
        groups = {n for n, c in self.policy['capabilities'].items()
                  if c.get('mcp_servers') and c.get('include_shared_servers', True)}
        self.assertEqual(set(access_server_groups(self.policy, 'diyfpv')), groups)
        for server in self.owners:
            if server in self.policy['local_mcp_key_grants']:
                with self.assertRaises(AnsibleFilterError):
                    access_server_groups(self.policy, server)
            else:
                self.assertTrue(access_server_groups(self.policy, server))

    def test_openwish_is_key_only_and_read_only(self):
        grant = self.policy['local_mcp_key_grants']['openwish']
        self.assertEqual(grant, {'client': 'hermes', 'tools': ['list_wishlists', 'list_ideas']})
        self.assertEqual(self.owners['openwish'], 'local')
        self.assertEqual(self.policy['login']['oauth_bindings'][grant['client']], 'daniel')
        # Until consent a mixed request also gets 401. Keep existing selections intact.
        for alias in self.policy['clients']:
            for site in ('local', 'remote'):
                self.assertNotIn('openwish', access_selection(self.policy, alias, self.owners, site).split(','))

    def test_better_mealie_is_the_only_recipe_server(self):
        self.assertEqual(self.policy['capabilities']['recipes']['mcp_servers'], ['mealie'])
        self.assertNotIn('mealie_trial', self.owners)
        for client in ('hermes', 'hermes-multipurpose', 'hermes-sabine', 'hermes-ailab-local'):
            self.assertIn('mealie', access_selection(self.policy, client, self.owners, 'local').split(','))
        catalog = yaml.safe_load((ROOT / 'roles/llm_tools/defaults/main.yml').read_text())
        server = catalog['litellm_mcp_servers']['mealie']
        self.assertEqual(server['command'], '/opt/better-mealie/src/.venv/bin/better-mealie-mcp')
        self.assertNotIn('install', server)
        tools = server['allowed_tools']
        self.assertEqual(len(tools), len(set(tools)))
        self.assertIn('list_recipes', tools)
        self.assertIn('create_households_mealplans', tools)
        self.assertNotIn('update_recipes_by_slug_image', tools)
        self.assertFalse(any(x in tool for tool in tools for x in ('admin', 'auth', 'token', 'export', 'assets', 'shared')))

    def test_private_cad_is_local_and_exclusive_to_its_baremetal_credential(self):
        from filter_plugins.access_policy import access_manifest
        self.assertEqual(access_selection(self.policy, 'hermes-cad', self.owners, 'local'),
                         'freecad,solidcraft')
        self.assertEqual(access_selection(self.policy, 'hermes-cad', self.owners, 'remote'), '')
        for site in ('local', 'remote'):
            manifest = access_manifest(self.policy, site)
            for subjects in (manifest['keys'], manifest['teams']):
                granted = {name for name, spec in subjects.items()
                           if 'cad_desktops' in spec.get('object_permission', {}).get('mcp_access_groups', [])}
                self.assertEqual(granted, {'hermes-cad'} if site == 'local' else set())

    def test_discovery_preserves_direct_craft_exception_and_site_partition(self):
        self.assertNotIn('craft_family', access_selection(self.policy, 'hermes-sabine', self.owners, 'remote'))
        self.assertIn('craft_family', access_selection(self.policy, 'hermes-multipurpose', self.owners, 'remote'))
        self.assertEqual(access_selection(self.policy, 'hermes-anna', self.owners, 'local'), 'wangp')

    def test_unknown_subject_group_member_and_capability_fail_closed(self):
        with self.assertRaises(AnsibleFilterError):
            access_grants(self.policy, 'typo')
        for field in ('members', 'capabilities'):
            p = copy.deepcopy(self.policy)
            p['client_groups']['household_agents'][field].append('typo')
            with self.assertRaises(AnsibleFilterError):
                access_grants(p, 'hermes')
        with self.assertRaises(AnsibleFilterError):
            access_server_groups(self.policy, 'typo')

    def test_conflicting_tool_allowlists_fail_instead_of_widening(self):
        self.policy['capabilities']['recipes']['tool_permissions'] = {'todoist': ['admin-delete-all']}
        with self.assertRaises(AnsibleFilterError):
            access_grants(self.policy, 'hermes')

    def test_login_membership_and_owner_do_not_grant_bot_permissions(self):
        before = access_grants(self.policy, 'hermes-anna')
        self.policy['login']['groups']['admins'].append('sabine')
        self.policy['login']['groups']['family'].remove('hausfee')
        self.policy['clients']['hermes-anna']['owner'] = 'daniel'
        self.assertEqual(before, access_grants(self.policy, 'hermes-anna'))
        self.assertIn('recipes', access_grants(self.policy, 'hermes-multipurpose')['mcp_access_groups'])
        self.assertNotIn('home_admin', access_grants(self.policy, 'hermes-sabine')['mcp_access_groups'])

    def test_person_name_is_not_a_client_identity(self):
        with self.assertRaises(AnsibleFilterError):
            access_grants(self.policy, 'daniel')

class ReconcileFieldsTest(unittest.TestCase):
    def test_unowned_fields_preserved_and_order_is_not_a_change(self):
        from scripts.reconcile_access_policy import changed_fields
        current = {'models': ['b', 'a'], 'object_permission': {
            'id': 'preserve', 'agents': None, 'mcp_access_groups': ['web'], 'vector_stores': ['private']}}
        self.assertEqual(changed_fields(current, {'models': ['a', 'b']}), {})
        self.assertEqual(changed_fields(current, current), {})
        result = changed_fields(current, {'object_permission': {'mcp_access_groups': ['web', 'recipes']}})
        self.assertEqual(result['object_permission']['vector_stores'], ['private'])
        self.assertEqual(result['object_permission']['id'], 'preserve')

    def test_tool_names_and_verified_ids_compare_equally(self):
        from scripts.reconcile_access_policy import changed_fields
        current = {'object_permission': {'mcp_tool_permissions': {'stable-id': ['read']}}}
        desired = {'object_permission': {'mcp_tool_permissions': {'todoist': ['read']}}}
        self.assertEqual(changed_fields(current, desired, {'stable-id': 'todoist'}), {})

class PocketGroupsTest(unittest.TestCase):
    def test_check_is_read_only_and_apply_removes_stale_membership(self):
        import contextlib
        import io
        import json
        import runpy
        import tempfile
        from unittest.mock import patch
        payload = {'users': {'daniel': {'id': 'daniel-id', 'email': 'd@example.invalid'}},
                   'groups': {'family': ['daniel'], 'admins': ['daniel']}}
        for check in (True, False):
            membership = {'family': ['daniel-id', 'stale-id'], 'admins': ['daniel-id']}
            writes = []
            def request(req, timeout):
                path = req.full_url.split('/api', 1)[1]
                if req.method == 'PUT':
                    writes.append(path)
                    membership[path.split('/')[2]] = json.loads(req.data)['userIds']
                    data = {}
                elif path.startswith('/users?'):
                    data = {'data': [{'username': 'daniel', **payload['users']['daniel']}]}
                elif path.startswith('/user-groups?'):
                    data = {'data': [{'id': n, 'name': n} for n in membership]}
                else:
                    data = {'users': [{'id': n} for n in membership[path.split('/')[2]]]}
                return io.BytesIO(json.dumps(data).encode())
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / 'secrets').mkdir()
                (root / 'secrets/automation-key').write_text('test-only')
                argv = ['family-users.py', folder, 'http://test'] + (['--check'] if check else [])
                with patch('sys.argv', argv), patch('sys.stdin', io.StringIO(json.dumps(payload))), \
                     patch('urllib.request.urlopen', request), contextlib.redirect_stdout(io.StringIO()):
                    runpy.run_path(str(ROOT / 'roles/pocket_id/files/family-users.py'), run_name='__main__')
                self.assertEqual(len(writes), 0 if check else 1)
                self.assertEqual(membership['family'], ['daniel-id', 'stale-id'] if check else ['daniel-id'])
                self.assertEqual(membership['admins'], ['daniel-id'])

class DeletionScopeTest(unittest.TestCase):
    def test_old_alias_only_and_identity_mismatch_fails_closed(self):
        from scripts.reconcile_access_policy import deletion_candidates
        old = {'key_alias': 'Hausfee', 'team_id': 'old-team', 'token': 'test-only'}
        current = {'key_alias': 'hermes-multipurpose', 'team_id': 'new-team', 'token': 'other-test-only'}
        self.assertEqual(deletion_candidates({'Hausfee': 'old-team'}, [old, current], {'hermes-multipurpose': {}}), {'Hausfee': 'test-only'})
        self.assertEqual(deletion_candidates({'Hausfee': 'old-team'}, [current], {}), {})
        with self.assertRaises(RuntimeError):
            deletion_candidates({'Hausfee': 'wrong-team'}, [old], {})
        with self.assertRaises(RuntimeError):
            deletion_candidates({'Hausfee': 'old-team'}, [old], {'Hausfee': {}})

class CatalogProjectionTest(unittest.TestCase):
    def test_remote_does_not_grant_local_recipes_and_local_has_no_todoist_tools(self):
        from scripts.reconcile_access_policy import for_catalog
        manifest = {'keys': {'family': {'object_permission': {
            'mcp_access_groups': ['recipes', 'shopping'],
            'mcp_tool_permissions': {'todoist': ['read']}}}}, 'teams': {}}
        local = for_catalog(manifest, {'mealie': {'access_groups': ['recipes']}})
        permission = local['keys']['family']['object_permission']
        self.assertEqual(permission['mcp_access_groups'], ['recipes'])
        self.assertNotIn('mcp_tool_permissions', permission)
        remote = for_catalog(manifest, {'todoist': {'access_groups': ['shopping']}})
        self.assertEqual(remote['keys']['family']['object_permission']['mcp_access_groups'], ['shopping'])

    def test_empty_explicit_server_list_revokes_instead_of_being_ignored(self):
        from scripts.reconcile_access_policy import for_catalog
        manifest = {'keys': {}, 'teams': {'t': {'object_permission': {'mcp_servers': ['craft']}},
                                          'u': {'object_permission': {'mcp_servers': []}}}}
        remote = for_catalog(manifest, {'todoist': {'access_groups': ['shopping']}})
        self.assertEqual(remote['teams']['t']['object_permission']['mcp_servers'], [])
        self.assertEqual(remote['teams']['u']['object_permission']['mcp_servers'], [])
        revoked = for_catalog({'keys': {'k': {'object_permission': {'mcp_tool_permissions': {}}}}, 'teams': {}}, {})
        self.assertEqual(revoked['keys']['k']['object_permission']['mcp_tool_permissions'], {})

    def test_model_catalog_projection_drops_absent_models_and_fails_closed(self):
        from filter_plugins.access_policy import access_models_for_catalog
        from scripts.reconcile_access_policy import for_catalog
        manifest = {
            'keys': {
                'local_hermes': {'models': ['home-hermes', 'gpt-6.2-sol-cpa', 'home-asr']},
                'admin': {'models': ['all-team-models', 'gpt-6.2-sol-cpa']},
                'unrestricted': {'models': []},
            },
            'teams': {
                'hermes-ailab': {'models': ['home-hermes', 'gpt-6.2-sol-cpa']},
            },
        }
        local = for_catalog(manifest, {}, {'home-hermes', 'home-asr'})
        self.assertEqual(local['keys']['local_hermes']['models'], ['home-hermes', 'home-asr'])
        self.assertEqual(local['keys']['admin']['models'], ['all-team-models'])
        self.assertEqual(local['keys']['unrestricted']['models'], [])
        self.assertEqual(local['teams']['hermes-ailab']['models'], ['home-hermes'])

        self.assertEqual(access_models_for_catalog(['home-asr', 'gpt-6.2-sol-cpa'], ['home-asr']), ['home-asr'])
        self.assertEqual(access_models_for_catalog([], ['home-asr']), [])
        with self.assertRaises(RuntimeError):
            for_catalog({'keys': {'cloud_only': {'models': ['gpt-6.2-sol-cpa']}}, 'teams': {}}, {}, {'home-asr'})
        with self.assertRaises(AnsibleFilterError):
            access_models_for_catalog(['gpt-6.2-sol-cpa'], ['home-asr'])


if __name__ == '__main__':
    unittest.main()
