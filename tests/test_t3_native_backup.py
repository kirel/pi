"""The recovery archive keeps uncommitted files and valid SQLite snapshots."""
import pathlib
import sqlite3
import tarfile
import tempfile
import unittest


class BackupTest(unittest.TestCase):
    def test_online_snapshot(self):
        script = pathlib.Path('roles/t3_code_native/files/backup.py').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            home = pathlib.Path(tmp) / 'home'
            backup = pathlib.Path(tmp) / 'backup'
            (home / '.t3').mkdir(parents=True)
            (home / 'code').mkdir()
            (home / 'code' / 'sample').write_text('uncommitted')
            (home / '.t3' / 'server-owner.sqlite').touch()
            with sqlite3.connect(home / '.t3' / 'state.sqlite') as db:
                db.execute('pragma journal_mode=wal')
                db.execute('create table sample(value)')
                db.execute('insert into sample values (1)')
                db.commit()
                code = script.replace("pathlib.Path('/home/t3')", f'pathlib.Path({str(home)!r})')
                code = code.replace("pathlib.Path('/var/backups/t3-code')", f'pathlib.Path({str(backup)!r})')
                exec(compile(code, '<backup>', 'exec'), {})
            with tarfile.open(next(backup.glob('*.tar.gz'))) as archive:
                self.assertEqual(archive.extractfile('code/sample').read(), b'uncommitted')
                restored = pathlib.Path(tmp) / 'restored.sqlite'
                restored.write_bytes(archive.extractfile('.t3/state.sqlite').read())
                self.assertFalse(any(n.endswith('-wal') for n in archive.getnames()))
                self.assertNotIn('.t3/server-owner.sqlite', archive.getnames())
            with sqlite3.connect(restored) as db:
                self.assertEqual(db.execute('select value from sample').fetchone(), (1,))
