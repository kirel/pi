#!/usr/bin/python3
"""Local recovery archive: online SQLite snapshots plus credentials/workspaces."""
import datetime
import pathlib
import sqlite3
import tarfile
import tempfile
import os

os.umask(0o077)
home = pathlib.Path('/home/t3')
root = pathlib.Path('/var/backups/t3-code')
root.mkdir(mode=0o700, exist_ok=True)
stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
target = root / (stamp + '.tar.gz')
with tempfile.TemporaryDirectory(dir=root) as staging:
    staging = pathlib.Path(staging)
    # server-owner.sqlite is an exclusive process lock, not application state.
    databases = [p for p in (home / '.t3').rglob('*.sqlite')
                 if p.name != 'server-owner.sqlite']
    def keep(info):
        parts = pathlib.PurePosixPath(info.name).parts
        if any(p in {'runtime', 'tools', 'node_modules', '.cache'} for p in parts):
            return None
        if info.name.endswith(('.sqlite', '.sqlite-wal', '.sqlite-shm', '.sqlite-journal')):
            return None
        return info
    with tarfile.open(str(target) + '.partial', 'w:gz') as archive:
        for name in ['.t3', '.codex', '.ssh', 'code']:
            path = home / name
            if path.exists():
                archive.add(path, arcname=name, filter=keep)
        for i, database in enumerate(databases):
            snapshot = staging / str(i)
            with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as source:
                with sqlite3.connect(snapshot) as destination:
                    source.backup(destination)
                    assert destination.execute('pragma quick_check').fetchone() == ('ok',)
            archive.add(snapshot, arcname=str(database.relative_to(home)))
    os.rename(str(target) + '.partial', target)
for old in sorted(root.glob('*.tar.gz'))[:-7]:
    old.unlink()
print('T3 recovery archive created:', target)
