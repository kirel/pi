"""Resolve the browser password on AI Lab; expose only revision/change metadata."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def op(*args):
    result = subprocess.run(['/usr/local/bin/op-sa', *args], capture_output=True)
    if result.returncode:
        raise RuntimeError('1Password operation failed; private output suppressed')
    return result.stdout


def atomic_write(path, data):
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def sync(reference, destination):
    vault, item_id, field = reference.removeprefix('op://').split('/')
    items = json.loads(op('item', 'list', '--vault', vault, '--format', 'json'))
    item = next(item for item in items if item['id'] == item_id)
    revision = json.dumps([reference, item['version']]).encode()
    target = Path(destination)
    marker = target.with_name(target.name + '.op-revision')
    if target.exists() and marker.exists() and marker.read_bytes() == revision:
        os.chmod(target, 0o600)
        os.chown(target, 0, 0)
        return False
    password = op('read', reference, '--no-newline')
    if not password or b'\n' in password or b'\r' in password:
        raise RuntimeError('Browser password must be a nonempty single line')
    atomic_write(target, password)
    atomic_write(marker, revision)
    return True


if __name__ == '__main__':
    try:
        print('changed' if sync(*sys.argv[1:]) else 'unchanged')
    except Exception:
        raise SystemExit('Browser credential synchronization failed; private output suppressed')
