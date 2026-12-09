import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import tomllib
import unittest

spec = importlib.util.spec_from_file_location(
    'steam_fedora', Path(__file__).resolve().parents[1] /
    'roles/wolf/files/configure-steam-fedora.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

CONFIG = '''config_version = 7
[[paired_clients]]
client_cert = "synthetic-pairing"
[[profiles]]
id = "user"
[[profiles.apps]]
title = 'Steam'
[profiles.apps.runner]
image = 'old-steam'
name = 'WolfSteam'
env = ['RUN_SWAY=1', 'NVIDIA_VISIBLE_DEVICES=synthetic-gpu']
base_create_json = """{"HostConfig":{"CapAdd":["SYS_ADMIN"],"SecurityOpt":["apparmor=unconfined","seccomp=unconfined"]}}"""
[[profiles.apps]]
title = 'Other'
[profiles.apps.runner]
image = 'keep-other'
name = 'OtherApp'
[[profiles]]
id = "second"
[[profiles.apps]]
title = 'Steam'
[profiles.apps.runner]
name = 'WolfSteam'
image = 'old-steam'
env = ['RUN_SWAY=true']
base_create_json = """{"HostConfig":{"CapAdd":["SYS_ADMIN"]}}"""
'''

SECCOMP = {'defaultAction': 'SCMP_ACT_ERRNO', 'syscalls': []}


class SteamFedoraTests(unittest.TestCase):
    def test_seccomp_only_adds_conditional_pivot_root(self):
        path = Path(__file__).resolve().parents[1] / 'roles/wolf/files/steam-seccomp.json'
        policy = json.loads(path.read_text())
        exception = policy['syscalls'].pop()
        self.assertEqual(exception['names'], ['pivot_root'])
        self.assertEqual(exception['action'], 'SCMP_ACT_ALLOW')
        self.assertEqual(exception['includes'], {'caps': ['CAP_SYS_ADMIN']})
        # Moby profiles a0fa70805f742f7da15b367770d802ea2a86c68b baseline.
        digest = hashlib.sha256(json.dumps(policy, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        self.assertEqual(digest, '8fbd0c8cf3e4bfe63e36a3584d2b5682e3a2aeade5986f1d699577edb4b14a9e')

    def test_existing_data_preserved_and_repeat_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / 'config.toml'
            config.write_text(CONFIG)
            homes = []
            for profile in ['user', 'second']:
                home = root / 'profile-data' / profile / 'WolfSteam'
                install = home / '.steam/debian-installation'
                (install / 'steamapps').mkdir(parents=True)
                (install / 'steam.sh').write_text('#!/bin/sh\nexit 0\n')
                marker = install / 'steamapps/installed-marker'
                marker.write_bytes(b'keep-installed-data')
                homes.append((home, marker, marker.stat().st_ino))
            self.assertTrue(module.apply(config, root, 'fedora-digest', SECCOMP))
            self.assertFalse(module.apply(config, root, 'fedora-digest', SECCOMP))
            result = tomllib.loads(config.read_text())
            self.assertEqual(result['paired_clients'], tomllib.loads(CONFIG)['paired_clients'])
            self.assertEqual(result['profiles'][0]['apps'][1]['runner']['image'], 'keep-other')
            self.assertEqual(result['profiles'][0]['apps'][0]['runner']['env'],
                             ['NVIDIA_VISIBLE_DEVICES=synthetic-gpu', 'RUN_GAMESCOPE=1'])
            host = json.loads(result['profiles'][0]['apps'][0]['runner']['base_create_json'])['HostConfig']
            self.assertEqual(host['CapAdd'], ['SYS_ADMIN'])
            self.assertEqual(host['SecurityOpt'][0], 'apparmor=wolf-steam')
            self.assertEqual(json.loads(host['SecurityOpt'][1].removeprefix('seccomp=')), SECCOMP)
            self.assertNotIn('unconfined', ' '.join(host['SecurityOpt']))
            for home, marker, inode in homes:
                mapped = home / '.local/share/Steam/steamapps/installed-marker'
                self.assertEqual(mapped.stat().st_ino, inode)
                self.assertEqual(marker.read_bytes(), b'keep-installed-data')

    def test_conflicting_destination_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / 'config.toml'
            config.write_text(CONFIG)
            home = root / 'profile-data/user/WolfSteam'
            install = home / '.steam/debian-installation'
            (install / 'steamapps').mkdir(parents=True)
            (install / 'steam.sh').touch()
            (home / '.local/share/Steam').mkdir(parents=True)
            with self.assertRaises(ValueError):
                module.apply(config, root, 'fedora-digest', SECCOMP)
            self.assertEqual(config.read_text(), CONFIG)


if __name__ == '__main__':
    unittest.main()
