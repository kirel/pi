import unittest
from pathlib import Path
import json
import subprocess
import sys
import tempfile

import yaml
from ansible.plugins.filter.core import FilterModule as CoreFilters
from jinja2 import Environment, StrictUndefined

from filter_plugins.litellm_models import config_for_site, local_model_names, partition_models


class ModelSitesTest(unittest.TestCase):
    def setUp(self):
        self.config = {'model_list': [
            {'model_name': 'gpu', 'litellm_params': {'api_key': 'local'}},
            {'model_name': 'cloud', 'litellm_params': {'api_key': 'destination'}},
            {'model_name': '*', 'litellm_params': {'model': '*'}}],
            'router_settings': {'model_group_alias': {'home': 'gpu', 'home-remote': 'cloud'},
                                'fallbacks': [{'home': ['home-remote']}]},
            'mcp_servers': {'craft': {'oauth2_client_secret': 'keep'}}}

    def test_partition_preserves_state_and_removes_cross_site_fallback(self):
        self.config['general_settings'] = {'pass_through_endpoints': [
            {'path': '/v1/audio/voices'}, {'path': '/other'}]}
        local = partition_models(self.config, 'local', ['gpu'])
        remote = partition_models(self.config, 'remote', ['gpu'])
        self.assertEqual([m['model_name'] for m in local['model_list']], ['gpu'])
        self.assertEqual([m['model_name'] for m in remote['model_list']], ['cloud', '*'])
        self.assertEqual(local['router_settings']['fallbacks'], [])
        self.assertEqual(remote['router_settings']['fallbacks'], [])
        self.assertEqual(remote['model_list'][0]['litellm_params']['api_key'], 'destination')
        self.assertEqual(local['mcp_servers'], self.config['mcp_servers'])
        self.assertEqual(local['router_settings']['model_group_alias'], {'home': 'gpu'})
        self.assertEqual(remote['general_settings']['pass_through_endpoints'], [{'path': '/other'}])
        self.assertEqual(local['general_settings'], self.config['general_settings'])

    def test_baseline_bytes_and_enabled_variants(self):
        self.assertEqual(config_for_site('original bytes\n', 'all', []), 'original bytes\n')
        self.assertEqual(local_model_names([{'alias': 'a', 'variants': {'fast': {}}},
                                           {'alias': 'b', 'enabled': False}], ['speech']),
                         ['speech', 'a', 'a-fast'])

    def test_empty_invalid_and_cyclic_fail_closed(self):
        for site, names in [('typo', ['gpu']), ('local', [])]:
            with self.assertRaises(ValueError):
                partition_models(self.config, site, names)
        self.config['router_settings']['model_group_alias'] = {'a': 'b', 'b': 'a'}
        with self.assertRaises(ValueError):
            partition_models(self.config, 'local', ['gpu'])

    def test_full_template_local_partition(self):
        env = Environment(undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
        env.filters.update(CoreFilters().filters())
        env.filters['litellm_config_for_site'] = config_for_site
        context = dict(llamaswap_enabled=True, model_group_alias={'home': 'gpu', 'home-remote': 'cloud'},
                       llamaswap_models=[{'alias': 'gpu', 'enabled': True, 'litellm_provider': 'openai', 'supports_function_calling': True,
                                         'supports_vision': False}],
                       llm_inference_host='lan', llamaswap_port=9292,
                       openrouter_models=['cloud'], litellm_extra_models=[],
                       litellm_fallbacks=[{'home': ['home-remote']}],
                       litellm_redis_container_name='redis', litellm_redis_port_container=6379,
                       litellm_master_key='test', litellm_mcp_selected_servers={},
                       litellm_trusted_proxy_ranges=['192.168.50.5/32'],
                       litellm_pass_through_endpoints=[], litellm_local_model_names=['gpu'])
        path = Path(__file__).parents[1] / 'roles/llm_tools/templates/litellm_config.yaml.j2'
        template = env.from_string(path.read_text())
        local = yaml.safe_load(template.render(context, litellm_model_site='local'))
        self.assertEqual([m['model_name'] for m in local['model_list']], ['gpu'])
        self.assertEqual(local['router_settings']['fallbacks'], [])
        self.assertEqual(local['general_settings']['mcp_trusted_proxy_ranges'], ['192.168.50.5/32'])
        original = path.read_text().split('\n', 1)[1].rsplit('{% endfilter %}', 1)[0]
        self.assertEqual(template.render(context, litellm_model_site='all'),
                         env.from_string(original).render(context))

    def test_cli_check_backup_and_idempotence(self):
        script = Path(__file__).parents[1] / 'filter_plugins/litellm_models.py'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'config.yaml'
            original = yaml.safe_dump(self.config)
            path.write_text(original)
            command = [sys.executable, str(script), '--config', str(path), '--site', 'local']
            checked = json.loads(subprocess.check_output(command, input='["gpu"]', text=True))
            self.assertTrue(checked['changed'])
            self.assertEqual(path.read_text(), original)
            applied = json.loads(subprocess.check_output(command + ['--apply'], input='["gpu"]', text=True))
            backup = Path(applied['backup'])
            self.assertEqual(backup.read_text(), original)
            self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
            repeated = json.loads(subprocess.check_output(command + ['--apply'], input='["gpu"]', text=True))
            self.assertFalse(repeated['changed'])
