"""Guard the pilot boundary: only one site changes, including on rollback."""
import pathlib
import re
import unittest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]

class OrcaPilotTest(unittest.TestCase):
    def test_scoped_replacement_preserves_mcp_and_other_sites(self):
        play = yaml.safe_load((ROOT / 'roles/pocket_id_proxy/tasks/desktop-route.yml').read_text())
        task = next(t for t in play if 'orca_site_pattern' in t.get('ansible.builtin.set_fact', {}))
        pattern = task['ansible.builtin.set_fact']['orca_site_pattern'].replace('{{ services[desktop_service].domain | regex_escape }}', re.escape('orcaslicer.kirelabs.org'))
        unrelated = 'solidcraft.kirelabs.org {\n route /mcp {\n  respond 403\n }\n}\n'
        basic = 'orcaslicer.kirelabs.org {\n reverse_proxy localhost:18576\n}\n'
        oidc = 'orcaslicer.kirelabs.org {\n reverse_proxy localhost:14207\n}'
        live = unrelated + basic + 'other.example {\n respond 200\n}\n'
        self.assertEqual(len(re.findall(pattern, live)), 1)
        changed = re.sub(pattern, lambda _: oidc, live)
        self.assertEqual(changed, live.replace(basic.rstrip(), oidc))
        self.assertEqual(re.sub(pattern, lambda _: basic.rstrip(), changed), live)

    def test_only_orca_uses_pilot_client_and_existing_admin_group(self):
        services = yaml.safe_load((ROOT / 'group_vars/all/services.yml').read_text())['services']
        self.assertEqual(services['orcaslicer']['auth']['groups'], '{{ access_policy.login.service_groups.default }}')
        self.assertEqual(services['solidcraft']['auth']['provider'], 'pocket_id')
        self.assertEqual(services['freecad']['auth']['provider'], 'pocket_id')
        self.assertNotIn('FILE__PASSWORD', (ROOT / 'roles/bambu_printer/templates/compose.yaml.j2').read_text())

    def test_legacy_publisher_cannot_restore_an_unprotected_route(self):
        publish = yaml.safe_load((ROOT / 'bambu-publish.yml').read_text())
        self.assertEqual(publish[0], {'import_playbook': 'orcaslicer-auth.yml'})
        for path in ('roles/cad_desktops/files/compose.yaml', 'roles/cad_desktops/files/compose.solidcraft.yaml'):
            self.assertNotIn('FILE__PASSWORD', (ROOT / path).read_text())
