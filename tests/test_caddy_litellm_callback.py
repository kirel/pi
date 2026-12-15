"""Regression tests for the LiteLLM UI directory and the route-only reload."""
import copy
from pathlib import Path
import re
import unittest

import jinja2

from roles.caddy.files.litellm_callback import CALLBACK, HOST, verify_delta


class CallbackTest(unittest.TestCase):
    def test_only_local_site_changes_and_rollback_removes_rule(self):
        folder = Path(__file__).resolve().parents[1] / 'roles/caddy/templates'
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(folder), trim_blocks=True,
                                 undefined=jinja2.StrictUndefined, keep_trailing_newline=True)
        env.filters.update(regex_replace=lambda value, pattern, repl: re.sub(pattern, repl, value),
                           bool=bool)
        template = env.get_template('Caddyfile.j2')
        args = dict(services={name: dict(target='test.lan', http_port=4000,
                                         domain=name + '.kirelabs.org')
                              for name in ('litellm', 'litellm-remote', 'openwish')},
                    vault_access_identity_emails={'daniel': 'test@example.invalid'},
                    homelab_nuc_ip='192.0.2.1', homeassistant_http_port=8123,
                    vault_hermes_monitoring_dozzle_token='test', dozzle_http_port=8080)
        enabled = template.render(**args)
        disabled = template.render(**args, caddy_litellm_callback_enabled=False)
        snippet = (folder / 'litellm-mcp-callback.caddy').read_text()
        self.assertIn(HOST + ' {\n' + snippet, enabled)
        self.assertEqual(enabled.count(snippet), 1)
        self.assertEqual(enabled.replace(snippet, ''), disabled)
        self.assertNotIn(CALLBACK, disabled)

    def test_reject_other_changes_even_inside_local_site(self):
        routes = [{'handle': [{'handler': 'static_response', 'abort': True}]},
                  {'handle': [{'handler': 'reverse_proxy'}]}]
        site = {'match': [{'host': [HOST]}], 'handle': [{'routes': routes}]}
        config = {'apps': {'http': {'servers': {'srv': {'routes': [site]}}}}}
        before = copy.deepcopy(config)
        routes.insert(0, {'group': 'group1',
                          'match': [{'method': ['GET', 'HEAD'], 'path': [CALLBACK]}],
                          'handle': [{'handler': 'rewrite', 'uri': CALLBACK + '/'}]})
        verify_delta(before, config)
        routes[0]['match'][0]['method'].append('POST')
        with self.assertRaises(ValueError):
            verify_delta(before, config)
        routes[0]['match'][0]['method'].pop()
        routes.pop(1)
        with self.assertRaises(ValueError):
            verify_delta(before, config)
