"""Preserve unrelated routes, credentials, permissions, and behavioral settings."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('reconcile_qwen', Path(__file__).parents[1] / 'roles/llm_inference/files/reconcile-qwen.py')
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.swap = {'models': {'qwen': {'cmd': 'old\n', 'cmdStop': 'stop\n'}, 'embedding': {'cmd': 'embed'}}, 'hooks': {'preload': ['embedding', 'qwen']}}
        self.gateway = {'model_list': [{'model_name': name, 'litellm_params': {'api_key': 'private-fixture', 'temperature': temp}, 'model_info': {'id': name, 'max_input_tokens': 262144}} for name, temp in [('qwen', 1), ('qwen-nothink', .7), ('embedding', 0)]], 'router_settings': {'model_group_alias': {'home': 'qwen'}}, 'mcp_servers': {'preserve': {'url': 'fixture'}}, 'general_settings': {'master_key': 'private-fixture'}}
        self.model = {'alias': 'qwen', 'cmd': 'new', 'cmd_stop': 'stop', 'variants': {'nothink': {}}, 'use_chat_completions_api': True, 'context_window': 262136}

    def test_scoped_update_and_idempotence(self):
        before = copy.deepcopy((self.swap, self.gateway))
        swap, gateway = module.reconcile(self.swap, self.gateway, self.model)
        self.assertEqual((self.swap, self.gateway), before)
        self.assertEqual(swap['models']['embedding'], self.swap['models']['embedding'])
        self.assertEqual(swap['hooks'], self.swap['hooks'])
        self.assertEqual(gateway['model_list'][2], self.gateway['model_list'][2])
        for field in ['router_settings', 'mcp_servers', 'general_settings']:
            self.assertEqual(gateway[field], self.gateway[field])
        for old, new in zip(self.gateway['model_list'][:2], gateway['model_list'][:2]):
            self.assertEqual(old['litellm_params']['api_key'], new['litellm_params']['api_key'])
            self.assertEqual(old['litellm_params']['temperature'], new['litellm_params']['temperature'])
            self.assertEqual(old['model_info']['id'], new['model_info']['id'])
            self.assertTrue(new['litellm_params']['use_chat_completions_api'])
            self.assertEqual(new['model_info']['max_input_tokens'], 262136)
        self.assertEqual((swap, gateway), module.reconcile(swap, gateway, self.model))

    def test_missing_or_duplicate_route_refused(self):
        for rows in [self.gateway['model_list'][1:], self.gateway['model_list'] + [self.gateway['model_list'][0]]]:
            gateway = copy.deepcopy(self.gateway); gateway['model_list'] = rows
            with self.assertRaises(AssertionError): module.reconcile(self.swap, gateway, self.model)

if __name__ == '__main__': unittest.main()
