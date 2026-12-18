"""Render both split scopes and check their shared DHCP contract."""
from ipaddress import ip_network
from pathlib import Path
import unittest

import jinja2
import yaml


ROOT = Path(__file__).resolve().parents[1]
ROLE = ROOT / "roles/pihole"


class SplitScopeTest(unittest.TestCase):
    def test_relay_identity_and_shared_reservations(self):
        tasks = yaml.safe_load((ROLE / "tasks/main.yml").read_text())
        compose = next(t["community.docker.docker_compose_v2"] for t in tasks
                       if t["name"] == "Start pihole")
        self.assertTrue(compose["wait"])
        self.assertGreater(compose["wait_timeout"], 0)
        env = compose["definition"]["services"]["pihole"]["environment"]
        self.assertEqual(env["FTLCONF_dhcp_active"], "false")
        self.assertEqual(env["FTLCONF_misc_etc_dnsmasq_d"], "true")

        jinja = jinja2.Environment(undefined=jinja2.StrictUndefined)
        jinja.filters["ansible.utils.ipaddr"] = lambda cidr, attr: getattr(ip_network(cidr), attr)
        template = jinja.from_string((ROLE / "templates/dhcp_conf.j2").read_text())
        hosts = yaml.safe_load((ROOT / "group_vars/all/dhcp.yml").read_text())["static_dhcp"]
        prefix = "192.168.50."
        pi, nuc = prefix + "4", prefix + "5"
        expected = set()
        for name, entry in hosts.items():
            ip = entry["ip"] if "ip" in entry else prefix + str(entry["ip_suffix"])
            tag = ",set:nopihole" if entry.get("nopihole") else ""
            expected.add(f"dhcp-host={entry['mac']},{ip},{entry.get('hostname', name)}{tag}")

        for relay, start, end in [(pi, 100, 174), (nuc, 175, 250)]:
            lines = template.render(
                ansible_host=relay, nameserver_pi_ip=pi, homelab_nuc_ip=nuc,
                dhcp_start=prefix + str(start), dhcp_end=prefix + str(end),
                cidr=prefix + "0/24", ip_prefix=prefix, static_dhcp=hosts,
                router_ip=prefix + "1", google_dns_servers=["8.8.8.8", "8.8.4.4"],
                tailscale_lan_route_gateway=nuc, tailscale_cgnat_cidr="100.64.0.0/10",
                tailscale_tailnet_domain="example.ts.net", tailscale_dns_ip="100.100.100.100",
            ).splitlines()
            self.assertFalse(any(line.startswith(("dhcp-authoritative", "dhcp-option=54,")) for line in lines))
            self.assertIn(f"dhcp-proxy={relay}", lines)
            self.assertIn(f"dhcp-range={prefix}{start},{prefix}{end},255.255.255.0,1h", lines)
            self.assertIn("dhcp-leasefile=/etc/pihole/dhcp.leases", lines)
            self.assertIn(f"dhcp-option=option:dns-server,{nuc},{pi}", lines)
            self.assertCountEqual([line for line in lines if line.startswith("dhcp-host=")], expected)
