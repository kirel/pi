import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('catalog', Path(__file__).parents[1] /
    'roles/litellm_remote/files/reconcile-mcp-catalog.py')
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


class RemoteCatalogTest(unittest.TestCase):
    def setUp(self):
        self.config = {'model_list': [{'model_name': 'keep'}], 'mcp_servers': {
            'cloud': {'url': 'old', 'auth_value': 'destination-only',
                      'env': {'TOKEN': 'destination'}, 'server_id': 'stable',
                      'oauth2_client_secret': 'independent'},
            'lan': {'url': 'lan'}}}
        self.manifest = {'cloud': {'url': 'new'}, 'lan': {'url': 'lan'}}
        self.owners = {'cloud': 'remote', 'lan': 'local'}

    def test_destination_state_and_other_config_are_preserved(self):
        result, plan = catalog.reconcile(self.config, self.manifest, self.owners)
        self.assertEqual(plan['changed_fields'], {'cloud': ['url']})
        self.assertEqual(result['model_list'], self.config['model_list'])
        for key in ('auth_value', 'env', 'server_id', 'oauth2_client_secret'):
            self.assertEqual(result['mcp_servers']['cloud'][key],
                             self.config['mcp_servers']['cloud'][key])
        self.assertEqual(self.config['mcp_servers']['cloud']['url'], 'old')

    def test_removal_requires_exact_closure_and_is_idempotent(self):
        with self.assertRaises(ValueError):
            catalog.reconcile(self.config, self.manifest, self.owners, 'remote')
        result, _ = catalog.reconcile(self.config, self.manifest, self.owners,
                                      'remote', ['lan'])
        repeated, plan = catalog.reconcile(result, self.manifest, self.owners, 'remote', ['lan'])
        self.assertEqual(repeated, result)
        self.assertEqual(plan, {'changed_fields': {}, 'removed': []})

    def test_unknown_servers_and_credential_changes_fail_closed(self):
        with self.assertRaises(ValueError):
            catalog.reconcile(self.config, {**self.manifest, 'new': {}},
                              {**self.owners, 'new': 'remote'})
        with self.assertRaises(ValueError):
            catalog.reconcile(self.config, {'cloud': {'auth_value': 'source'},
                                           'lan': {}}, self.owners)

    def test_retained_client_route_preserves_destination_state(self):
        result, plan = catalog.reconcile(self.config, self.manifest, self.owners,
                                        'local', retained_servers=['cloud'])
        self.assertEqual(set(result['mcp_servers']), {'cloud', 'lan'})
        self.assertEqual(result['mcp_servers']['cloud']['auth_value'], 'destination-only')
        self.assertEqual(plan['removed'], [])
        with self.assertRaises(ValueError):
            catalog.reconcile(self.config, self.manifest, self.owners,
                              'local', retained_servers=['unknown'])
