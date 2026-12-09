#!/usr/bin/env python3
"""Pin existing Steam runners and reuse their home without moving game data."""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
import tomllib


def configure(text, image, seccomp):
    before = tomllib.loads(text)
    expected = copy.deepcopy(before)
    profiles = []
    for profile in expected['profiles']:
        for app in profile.get('apps', []):
            if app.get('runner', {}).get('name') == 'WolfSteam':
                if not re.fullmatch(r'[A-Za-z0-9_-]+', profile['id']):
                    raise ValueError('Unsafe profile directory')
                app['runner']['image'] = image
                # Fedora Sway/wlroots aborts on Wolf's legacy DRM announcement.
                # GOW's supported Gamescope launcher retains Vulkan acceleration.
                env = app['runner'].get('env', [])
                app['runner']['env'] = [v for v in env if not v.startswith(
                    ('RUN_SWAY=', 'RUN_GAMESCOPE='))] + ['RUN_GAMESCOPE=1']
                app['runner']['base_create_json'] = secure_runner(app['runner']['base_create_json'], seccomp)
                profiles.append(profile['id'])

    def update(match):
        block = match[0]
        app = tomllib.loads('[[profiles]]\nid = "scope"\n' + block)['profiles'][0]['apps'][0]
        if app.get('runner', {}).get('name') != 'WolfSteam':
            return block
        result, count = re.subn(r'''(?m)^([ \t]*image\s*=\s*)(['"])[^\r\n]*?\2[ \t]*$''',
                                lambda m: m[1] + json.dumps(image), block)
        if count != 1:
            raise ValueError('Ambiguous Steam image field')
        env = [v for v in app['runner'].get('env', []) if not v.startswith(
            ('RUN_SWAY=', 'RUN_GAMESCOPE='))] + ['RUN_GAMESCOPE=1']
        result, count = re.subn(
            r'''(?m)^([ \t]*env\s*=\s*)\[(?:\s|,|'[^']*'|"(?:[^"\\]|\\.)*")*\]''',
            lambda m: m[1] + json.dumps(env), result)
        if count != 1:
            raise ValueError('Ambiguous Steam environment field')
        result, count = re.subn(r"(?ms)(\bbase_create_json\s*=\s*)('''|\"\"\")(.*?)\2",
                                lambda m: m[1] + "'''" + secure_runner(m[3], seccomp) + "'''", result)
        if count != 1:
            raise ValueError('Ambiguous Steam container options')
        return result

    result = re.sub(r'(?ms)^[ \t]*\[\[profiles\.apps\]\].*?(?=^[ \t]*\[\[profiles(?:\.apps)?\]\]|\Z)',
                    update, text)
    if not profiles or tomllib.loads(result) != expected:
        raise ValueError('Unexpected configuration change')
    return result, sorted(set(profiles))


def secure_runner(text, seccomp):
    options = json.loads(text)
    host = options.setdefault('HostConfig', {})
    other = [v for v in host.get('SecurityOpt', []) if not v.startswith(('apparmor=', 'seccomp='))]
    host['SecurityOpt'] = other + ['apparmor=wolf-steam', 'seccomp=' + json.dumps(seccomp, separators=(',', ':'))]
    return json.dumps(options, indent=2)


def apply(config, state_dir, image, seccomp):
    original = config.read_text()
    updated, profiles = configure(original, image, seccomp)
    homes = [state_dir / 'profile-data' / p / 'WolfSteam' for p in profiles]
    for home in homes:
        old = home / '.steam/debian-installation'
        target = home / '.local/share/Steam'
        if not (old / 'steam.sh').is_file() or not (old / 'steamapps').is_dir():
            raise ValueError('Existing Steam installation is missing')
        if target.exists() or target.is_symlink():
            if not target.is_symlink() or target.resolve() != old.resolve():
                raise ValueError('Fedora path already contains a different installation')
    changed = updated != original
    for home in homes:
        target = home / '.local/share/Steam'
        owner = home.stat()
        for directory in [home / '.local', home / '.local/share']:
            if not directory.exists():
                directory.mkdir()
                os.chown(directory, owner.st_uid, owner.st_gid)
        if not target.is_symlink():
            target.symlink_to('../../.steam/debian-installation')
            os.lchown(target, owner.st_uid, owner.st_gid)
            changed = True
    if updated != original:
        backup = config.with_name(config.name + f'.steam-backup-{time.time_ns()}')
        shutil.copy2(config, backup)
        backup.chmod(0o600)
        owner = config.stat()
        fd, temp = tempfile.mkstemp(dir=config.parent)
        try:
            with os.fdopen(fd, 'w') as output:
                output.write(updated)
            os.chmod(temp, owner.st_mode & 0o777)
            os.chown(temp, owner.st_uid, owner.st_gid)
            os.replace(temp, config)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
    return changed


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('config', type=Path)
    parser.add_argument('state_dir', type=Path)
    parser.add_argument('image')
    parser.add_argument('seccomp', type=Path)
    args = parser.parse_args()
    print('changed' if apply(args.config, args.state_dir, args.image,
                             json.loads(args.seccomp.read_text())) else 'unchanged')
