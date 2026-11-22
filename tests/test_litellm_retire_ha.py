import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('retire_ha', Path(__file__).resolve().parents[1] / 'roles/litellm_remote/files/retire-ha-mcp.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class RetirementTest(unittest.TestCase):
    def test_preserves_other_overrides_and_is_idempotent(self):
        compose = {'services': {'ha-mcp': {'image': 'existing'}, 'proxy': {'depends_on': {'ha-mcp': {}, 'postgres': {}}}}}
        dns = 'services:\n  proxy:\n    dns: !override [1.1.1.1]\n  ha-mcp:\n    dns: !override [1.1.1.1]\n  cpa:\n    dns: !override [1.1.1.1]\n'
        desired, output = module.retire(compose, {'mcp_servers': {}}, dns)
        self.assertEqual(desired['services']['ha-mcp']['profiles'], ['retired-lan'])
        self.assertEqual(desired['services']['proxy']['depends_on'], {'postgres': {}})
        self.assertEqual(output, dns.replace('  ha-mcp:\n    dns: !override [1.1.1.1]\n', ''))
        self.assertEqual(module.retire(desired, {'mcp_servers': {}}, output), (desired, output))
        self.assertNotIn('profiles', compose['services']['ha-mcp'])

    def test_refuses_unclosed_consumers(self):
        base = {'services': {'ha-mcp': {}, 'proxy': {}}}
        with self.assertRaises(ValueError):
            module.retire(base, {'mcp_servers': {'hamcp': {}}}, '')
        base['services']['other'] = {'depends_on': ['ha-mcp']}
        with self.assertRaises(ValueError):
            module.retire(base, {}, '')
        del base['services']['other']
        base['services']['ha-mcp']['ports'] = ['8000:8000']
        with self.assertRaises(ValueError):
            module.retire(base, {}, '')
