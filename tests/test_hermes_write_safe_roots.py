"""Writable skill mounts must also pass the file-tools safe-root guard."""
import json
import unittest
from pathlib import Path

from ansible.plugins.filter.core import FilterModule
from jinja2 import Environment, StrictUndefined


class HermesWriteSafeRootsTest(unittest.TestCase):
    def test_rendered_roots_preserve_overrides_workspaces_and_mount_boundaries(self):
        env = Environment(undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
        filters = FilterModule().filters()
        env.filters.update({name: filters[name] for name in ('combine', 'bool', 'to_json')})
        template = env.from_string((Path(__file__).resolve().parents[1] /
                                   'roles/hermes_docker/templates/agent.env.j2').read_text())
        context = dict(
            hermes_container_data_dir='/opt/data', hermes_docker_runtime_env={},
            hermes_docker_effective_global_env={}, hermes_docker_agents_env={},
            hermes_docker_agents_env_secret={},
            hermes_docker_shared_workspaces=[dict(name='marian-nele-shared',
                                                agents=['marian', 'nele'])],
            hermes_docker_shared_workspaces_container_dir='/shared-workspaces',
            hermes_docker_agents_external_skill_dirs={
                'multipurpose': [dict(container_dir='/skills/household', read_only=False),
                                 dict(container_dir='/skills/global'),
                                 dict(container_dir='/skills/family', read_only=True),
                                 dict(container_dir='/skills/caddy-proxy', read_only=True)]},
            hermes_docker_agent_domain_suffix='example.test',
            hermes_docker_agent_caddy_dashboard_subdomain='dashboard',
            hermes_docker_agent_caddy_sites_dir='/opt/data/caddy/sites',
            hermes_docker_agent_caddy_static_dir='/opt/data/caddy/static',
            hermes_docker_agent_caddy_admin='127.0.0.1:2019')
        cases = [
            ('multipurpose', {}, '/opt/data:/skills/household'),
            ('anna', {}, '/opt/data'),
            ('local', {}, '/opt/data'),
            ('local', {'hermes_container_data_dir': '/alternate-data'}, '/alternate-data'),
            ('marian', {}, '/opt/data:/shared-workspaces/marian-nele-shared'),
            ('nele', {}, '/opt/data:/shared-workspaces/marian-nele-shared'),
            ('multipurpose', {'hermes_docker_effective_global_env': {
                'HERMES_WRITE_SAFE_ROOT': '/custom'}}, '/custom:/skills/household'),
            ('multipurpose', {'hermes_docker_agents_env': {'multipurpose': {
                'HERMES_WRITE_SAFE_ROOT': '/custom:/skills/household'}}},
             '/custom:/skills/household'),
            ('marian', {'hermes_docker_agents_env': {'marian': {
                'HERMES_WRITE_SAFE_ROOT': '/custom:/shared-workspaces/marian-nele-shared'}}},
             '/custom:/shared-workspaces/marian-nele-shared'),
            ('multipurpose', {
                'hermes_docker_runtime_env': {'HERMES_WRITE_SAFE_ROOT': '/runtime'},
                'hermes_docker_effective_global_env': {'HERMES_WRITE_SAFE_ROOT': '/global'},
                'hermes_docker_agents_env': {'multipurpose': {'HERMES_WRITE_SAFE_ROOT': '/agent'}},
                'hermes_docker_agents_env_secret': {'multipurpose': {
                    'HERMES_WRITE_SAFE_ROOT': '/agent-secret-override'}}},
             '/agent-secret-override:/skills/household'),
        ]
        for agent, overrides, expected in cases:
            with self.subTest(agent=agent, overrides=overrides):
                rendered = template.render(context | overrides | {'agent_name': agent})
                values = dict(line.split('=', 1) for line in rendered.splitlines()
                              if line and not line.startswith('#'))
                self.assertEqual(json.loads(values['HERMES_WRITE_SAFE_ROOT']), expected)


if __name__ == '__main__':
    unittest.main()
