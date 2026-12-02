import importlib.util
from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location(
    'migration', ROOT / 'roles/agentgateway/files/migrate-cloud.py')
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


class RemoteMigrationTest(unittest.TestCase):
    def setUp(self):
        self.models = ['gpt-6.1-sol-cpa']
        self.config = {'llm': {'providers': [
            {'name': 'cpa', 'params': {'baseUrl': 'http://192.168.50.5:8317/v1', 'apiKey': '$CPA_API_KEY'}},
            {'name': 'llamaswap', 'params': {'baseUrl': 'http://local/v1'}}],
            'models': [{'name': name, 'provider': {'reference': 'cpa'},
                        'params': {'model': name.removesuffix('-cpa')}} for name in self.models]},
            'mcp': {'targets': ['existing-target']}}
        self.config['llm']['models'].append({'name': 'home', 'provider': {'reference': 'llamaswap'}, 'params': {'model': 'local'}})

    def test_only_cloud_routes_change_and_second_run_is_noop(self):
        result = migration.migrate(self.config, 'https://remote/v1', self.models)
        self.assertEqual(result['mcp'], self.config['mcp'])
        self.assertEqual(result['llm']['models'][-1], self.config['llm']['models'][-1])
        self.assertEqual(result['llm']['providers'][-1], self.config['llm']['providers'][-1])
        self.assertEqual(result['llm']['models'][0]['params']['model'], self.models[0])
        self.assertEqual(migration.migrate(result, 'https://remote/v1', self.models), result)
        self.assertEqual(self.config['llm']['providers'][0]['name'], 'cpa')

    def test_modified_ui_routes_require_review(self):
        self.config['llm']['models'][0]['params']['model'] = 'different-model'
        with self.assertRaises(AssertionError):
            migration.migrate(self.config, 'https://remote/v1', self.models)

    def test_retired_gemini_route_is_removed_from_old_and_migrated_configs(self):
        for provider in ('cpa', 'remote-litellm'):
            with self.subTest(provider=provider):
                result = self.config
                if provider == 'remote-litellm':
                    result = migration.migrate(result, 'https://remote/v1', self.models)
                result['llm']['models'].append({
                    'name': 'gemini-3.8-flash-high-cpa',
                    'provider': {'reference': provider},
                    'params': {'model': 'gemini-3.8-flash-high' if provider == 'cpa'
                               else 'gemini-3.8-flash-high-cpa'},
                })
                updated = migration.migrate(result, 'https://remote/v1', self.models)
                self.assertEqual([model['name'] for model in updated['llm']['models']],
                                 ['gpt-6.1-sol-cpa', 'home'])

    def test_key_policy_has_no_mcp_or_admin_routes(self):
        defaults = yaml.safe_load((ROOT / 'roles/agentgateway/defaults/main.yml').read_text())
        self.assertEqual(defaults['agentgateway_remote_models'], self.models)
        self.assertEqual(defaults['agentgateway_remote_allowed_routes'],
                         ['/v1/models', '/v1/chat/completions', '/v1/responses'])

    def test_other_cpa_credential_consumer_blocks_migration(self):
        self.config['llm']['providers'][-1]['params']['apiKey'] = '$CPA_API_KEY'
        with self.assertRaises(AssertionError):
            migration.migrate(self.config, 'https://remote/v1', self.models)
