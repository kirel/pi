"""Only the private LiteLLM UI directory may gain a canonical rewrite."""
import copy
from pathlib import Path
import unittest

import jinja2

from roles.litellm_remote.files.mcp_callback import CALLBACK, HOST, without_callback


class RemoteCallbackTest(unittest.TestCase):
    def test_only_private_remote_service_gains_rule(self):
        env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True, undefined=jinja2.StrictUndefined)
        env.filters['bool'] = bool
        path = Path(__file__).parents[1] / 'roles/litellm_remote/templates/Caddyfile.j2'
        template = env.from_string(path.read_text())
        services = {
            'litellm-remote': dict(domain=HOST, target='proxy', http_port=4000, proxy_host='edge'),
            'neighbor': dict(domain='neighbor.example', target='neighbor', http_port=80, proxy_host='edge'),
            'share': dict(domain='share.example', public_ingress=dict(
                host='edge', upstream='100.64.0.1:443', allow=[dict(method='GET', path='/viewer')])),
        }
        args = dict(services=services, inventory_hostname='edge',
                    vault_access_identity_emails={'daniel': 'test@example.invalid'})
        old = template.render(**args, litellm_remote_callback_enabled=False)
        new = template.render(**args)
        start = new.index(HOST + ' {\n') + len(HOST + ' {\n')
        end = new.index('    tls {', start)
        self.assertIn('method GET HEAD', new[start:end])
        self.assertIn('path ' + CALLBACK + '\n', new[start:end])
        self.assertIn('rewrite @mcp_callback ' + CALLBACK + '/\n', new[start:end])
        self.assertEqual(new[:start] + new[end:], old)
        self.assertNotIn(CALLBACK, old)
        self.assertIn('respond @outside_tailnet', old)

    def test_exact_delta_and_access_boundary(self):
        rules = [{'handle': [{'handler': 'static_response', 'status_code': 403}]},
                 {'handle': [{'handler': 'reverse_proxy'}]}]
        site = {'match': [{'host': [HOST]}], 'handle': [{'routes': rules}]}
        config = {'apps': {'http': {'servers': {
            'private': {'listen': [':443'], 'routes': [site]},
            'public': {'listen': [':8443'], 'routes': []},
        }}}}
        before = copy.deepcopy(config)
        self.assertEqual(without_callback(before), (before, False))
        rules.insert(0, {'group': 'group1',
                         'match': [{'method': ['GET', 'HEAD'], 'path': [CALLBACK]}],
                         'handle': [{'handler': 'rewrite', 'uri': CALLBACK + '/'}]})
        self.assertEqual(without_callback(config), (before, True))
        config['apps']['http']['servers']['public']['routes'].append({'handle': []})
        self.assertNotEqual(without_callback(config)[0], before)
        rules[0]['match'][0]['method'].append('POST')
        with self.assertRaises(ValueError):
            without_callback(config)
        rules[0]['match'][0]['method'].pop()
        rules.pop(1)
        with self.assertRaises(ValueError):
            without_callback(config)
