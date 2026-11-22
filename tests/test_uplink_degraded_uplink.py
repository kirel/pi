"""Uplink recovery, bounded quality measurement and secret-safe Kuma push."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest

import yaml
from jinja2 import Template, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]

class Loader(yaml.SafeLoader):
    pass

Loader.add_constructor('!unsafe', lambda loader, node: loader.construct_scalar(node))

def load(path):
    return yaml.load((ROOT / path).read_text(), Loader=Loader)

class RecoveryTest(unittest.TestCase):
    def test_no_unsupported_flags_or_shared_args(self):
        common = load('group_vars/all/tailscale.yml')
        self.assertNotIn('tailscale_degraded_uplink_args', common)
        for group in ('homelab', 'nameserver'):
            args = Template(load(f'group_vars/{group}.yml')['tailscale_args'],
                            undefined=StrictUndefined).render(**common)
            self.assertNotIn('--mtu', args)
            self.assertNotIn('--derp-server-region', args)
            self.assertIn('--advertise-routes=192.168.50.0/24', args)

    def test_retired_lte_clamps_absent(self):
        values = load('group_vars/homelab.yml')
        for name in ('tailscale_router_tailnet_mtu_workaround',
                     'tailscale_router_hetzner_mtu_workaround'):
            self.assertNotIn(name, values)
        tasks = (ROOT / 'roles/tailscale_router/tasks/main.yml').read_text()
        self.assertNotIn('tailscale-tailnet-mtu.service.j2', tasks)
        self.assertNotIn('tailscale-hetzner-mtu.service.j2', tasks)
        self.assertIn('LAN to Tailnet SNAT', tasks)
        self.assertIn('retire-mtu.yml', tasks)
        cleanup = load('roles/tailscale_router/tasks/retire-mtu.yml')
        stop = next(t for t in cleanup if t['name'].startswith('Stop'))
        self.assertEqual(stop['ansible.builtin.systemd_service']['state'], 'stopped')
        self.assertFalse(stop['ansible.builtin.systemd_service']['enabled'])
        remove = next(t for t in cleanup if t['name'].startswith('Remove'))
        self.assertEqual(remove['ansible.builtin.file']['state'], 'absent')
        self.assertEqual(set(remove['loop']), {'tailscale-hetzner-mtu.service',
                                              'tailscale-tailnet-mtu.service'})

    def test_secure_push_and_scoped_tag(self):
        defaults = load('roles/monitoring/defaults/main.yml')
        service = Template((ROOT / 'roles/monitoring/templates/uplink-probe.service.j2').read_text(),
                           undefined=StrictUndefined).render(**defaults)
        self.assertIn('UPLINK_PROBE_PUSH_CONFIG=/etc/uplink-probe.curl', service)
        self.assertNotIn('PUSH_URL=', service)
        self.assertEqual(defaults['monitoring_uplink_probe_bytes'], 262144)
        tasks = load('roles/monitoring/tasks/uplink-probe.yml')
        secret_block = next(t for t in tasks if 'block' in t)
        self.assertTrue(all(t['no_log'] and t['diff'] is False for t in secret_block['block']))
        self.assertEqual(secret_block['block'][1]['ansible.builtin.copy']['mode'], '0600')
        self.assertIn('tags: [uplink-probe]', (ROOT / 'roles/monitoring/tasks/main.yml').read_text())
        self.assertGreater(defaults['monitoring_autokuma_static_entities']['uplink-throughput']['interval'], 600)

class ProbeTest(unittest.TestCase):
    def run_probe(self, *, output='8192 0.5 200', rc=0, loss=0, env=None,
                  second_output=None, second_rc=0, fallback=False, push=False, push_ok=True):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            ping = path / 'ping'
            ping.write_text('#!/bin/bash\n' + (
                'if [[ "$*" == *8.8.8.8* || "$*" == *2606:4700:4700::* ]]; then\n'
                'echo "5 packets transmitted, 0 received, 100% packet loss"; exit 1; fi\n'
                if fallback else '') +
                f'echo "5 packets transmitted, 5 received, {loss}% packet loss, time 2505ms"\n' +
                ('echo "rtt min/avg/max/mdev = 10.000/20.000/30.000/5.000 ms"\n' if loss < 100 else ''))
            curl = path / 'curl'
            curl.write_text('#!/bin/bash\n'
                'if [[ "$*" == *--config* ]]; then\n'
                f'printf "%s\\n" "$*" > "{path / "push-args"}"\n'
                f'echo \'{{"ok": {str(push_ok).lower()}}}\'; exit 0; fi\n' +
                (f'if [[ "$1" == -6 ]]; then echo "{second_output}"; exit {second_rc}; fi\n'
                 if second_output else '') + f'echo "{output}"; exit {rc}\n')
            ping.chmod(0o755); curl.chmod(0o755)
            config = path / 'push.curl'
            config.write_text('url = "http://localhost/api/push/fake-test-secret"\n')
            environ = {**os.environ, 'PATH': f'{temp}:{os.environ["PATH"]}',
                       'UPLINK_PROBE_PUSH_CONFIG': str(config) if push else ''}
            environ.update(env or {})
            result = subprocess.run(['bash', str(ROOT / 'scripts/uplink-probe.sh')],
                                    env=environ, text=True, capture_output=True, timeout=10)
            payload = json.loads(result.stdout.splitlines()[0])
            args = (path / 'push-args').read_text() if (path / 'push-args').exists() else ''
            return result, payload, args

    def test_small_sample_does_not_misclassify_tls_overhead(self):
        result, data, _ = self.run_probe(output='8192 0.6 200')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(data['state'], 'ok')
        self.assertLess(data['ipv4_kbps'], 512)

    def test_large_healthy_sample(self):
        result, data, _ = self.run_probe(output='262144 0.8 200', env={'UPLINK_PROBE_BYTES': '262144'})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(data['state'], 'ok')

    def test_completed_but_throttled_sample(self):
        result, data, args = self.run_probe(output='262144 8 200', env={'UPLINK_PROBE_BYTES': '262144'}, push=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(data['state'], 'degraded')
        self.assertIn('status=down', args)
        self.assertIn('reachable but impaired', args)
        self.assertNotIn('fake-test-secret', args + result.stdout + result.stderr)

    def test_partial_body_with_ping_is_degraded(self):
        result, data, _ = self.run_probe(output='1000 15 200', rc=28)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(data['state'], 'degraded')
        self.assertEqual(data['ipv4_https_ok'], 0)

    def test_complete_body_but_curl_error(self):
        result, data, _ = self.run_probe(rc=28)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(data['ipv4_https_ok'], 0)

    def test_http_error_and_redirect_are_not_healthy(self):
        for code in (301, 403, 500):
            with self.subTest(code=code):
                result, data, _ = self.run_probe(output=f'8192 0.1 {code}')
                self.assertEqual(result.returncode, 1)
                self.assertEqual(data['ipv4_https_ok'], 0)

    def test_offline_is_distinct_from_degraded(self):
        result, data, args = self.run_probe(output='0 6 000', rc=7, loss=100, push=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(data['state'], 'down')
        self.assertIn('no ping or successful HTTPS', args)
        self.assertIn('ping=0', args)
        self.assertNotIn('possible throttling', args)

    def test_one_family_failure_is_degraded(self):
        result, data, _ = self.run_probe(second_output='0 6 000', second_rc=7)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(data['state'], 'degraded')

    def test_packet_loss_is_degraded(self):
        result, data, _ = self.run_probe(loss=40)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(data['state'], 'degraded')

    def test_alternate_ping_target_is_tried(self):
        result, data, _ = self.run_probe(fallback=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(data['ipv4_loss_pct'], 0)

    def test_push_rejection_is_failure(self):
        result, _, _ = self.run_probe(push=True, push_ok=False)
        self.assertEqual(result.returncode, 3)
        self.assertIn('Kuma rejected heartbeat', result.stderr)

if __name__ == '__main__':
    unittest.main()
