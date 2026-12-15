import unittest
from pathlib import Path

import yaml
from ansible.errors import AnsibleFilterError
from ansible.plugins.filter.core import FilterModule
from jinja2 import Environment, StrictUndefined
from filter_plugins.litellm_mcp import litellm_mcp_for_site


class MCPSitesTest(unittest.TestCase):
    def setUp(self):
        defaults = yaml.safe_load((Path(__file__).parents[1] /
                                  "roles/llm_tools/defaults/main.yml").read_text())
        self.catalog = defaults["litellm_mcp_servers"]
        self.owners = defaults["litellm_mcp_site_owners"]
        self.assertEqual(defaults["litellm_mcp_site"], "all")
        self.defaults = defaults
        self.defaults['playbook_dir'] = str(Path(__file__).parents[1])
        self.defaults['lookup'] = lambda kind, path: Path(path).read_text()

    def test_all_renders_identically_to_unselected_templates(self):
        env = Environment(undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
        env.filters.update(FilterModule().filters())
        # Ansible materializes filter iterators; plain Jinja does not.
        items2dict = env.filters["items2dict"]
        env.filters["items2dict"] = lambda values: items2dict(list(values))
        self.defaults["litellm_mcp_selected_servers"] = litellm_mcp_for_site(
            self.catalog, self.owners)
        folder = Path(__file__).parents[1] / "roles/llm_tools/templates"
        mcp = (folder / "litellm_config.yaml.j2").read_text().split(
            "mcp_servers:\n", 1)[1].split("general_settings:", 1)[0]
        dockerfile = (folder / "Dockerfile.litellm.j2").read_text()
        for source in (mcp, dockerfile):
            before = source.replace("litellm_mcp_selected_servers", "litellm_mcp_servers")
            self.assertEqual(env.from_string(before).render(self.defaults),
                             env.from_string(source).render(self.defaults))

    def test_openwish_has_one_local_api_registration_and_no_yaml_copy(self):
        server = self.catalog['openwish']
        self.assertIs(server['managed_by_api'], True)
        self.assertEqual(self.owners['openwish'], 'local')
        self.assertEqual(server['auth_type'], 'oauth2')
        self.assertEqual(server['oauth2_flow'], 'authorization_code')
        self.assertEqual(server['credentials'], {'scopes': ['wishlist.items'],
                                                 'upstream_resource': server['url']})
        for flag in ('allow_all_keys', 'available_on_public_internet',
                     'delegate_auth_to_upstream', 'oauth_passthrough'):
            self.assertIs(server[flag], False)
        template = Path(__file__).parents[1] / 'roles/llm_tools/templates/litellm_config.yaml.j2'
        section = template.read_text().split('mcp_servers:\n', 1)[1].split('general_settings:', 1)[0]
        env = Environment(undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
        env.filters.update(FilterModule().filters())
        rendered = env.from_string(section).render(litellm_mcp_selected_servers={'openwish': server})
        self.assertFalse(rendered.strip())

    def test_baseline_and_partition_preserve_definitions(self):
        self.assertEqual(litellm_mcp_for_site(self.catalog, self.owners), self.catalog)
        local = litellm_mcp_for_site(self.catalog, self.owners, "local")
        remote = litellm_mcp_for_site(self.catalog, self.owners, "remote")
        self.assertFalse(local.keys() & remote.keys())
        self.assertEqual(local | remote, self.catalog)
        self.assertIn("home_assistant", local)
        self.assertIn("t3_code", local)
        self.assertIn("craft", remote)
        self.assertIn("craft_family", remote)

    def test_unknown_or_unowned_servers_fail_closed(self):
        for owners, site in ((self.owners, "typo"),
                             ({**self.owners, "unknown": "local"}, "all"),
                             ({}, "all"),
                             ({**self.owners, "t3_code": "typo"}, "all")):
            with self.subTest(site=site, owners=owners):
                with self.assertRaises(AnsibleFilterError):
                    litellm_mcp_for_site(self.catalog, owners, site)

    def test_only_explicit_compatibility_servers_are_retained(self):
        retained = ['n8n', 'github', 'diyfpv', 'regfish']
        selected = litellm_mcp_for_site(self.catalog, self.owners, 'local', retained)
        local = litellm_mcp_for_site(self.catalog, self.owners, 'local')
        self.assertEqual(set(selected) - set(local), set(retained))
        for name in retained:
            self.assertEqual(selected[name], self.catalog[name])
        with self.assertRaises(AnsibleFilterError):
            litellm_mcp_for_site(self.catalog, self.owners, 'local', ['unknown'])
