import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).parents[1] / 'roles/bambu_printer/files/configure-lan.py'


class LanConfigTest(unittest.TestCase):
    def test_seed_preserves_existing_settings_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'OrcaSlicer.conf'
            original = {'app': {'theme': 'dark'}, 'local_machines': {'other': {'dev_name': 'keep'}}}
            path.write_text(json.dumps(original))
            env = {'PRINTER_SERIAL': 'test-serial', 'PRINTER_HOST': '192.0.2.1',
                   'PRINTER_TOKEN': 'fixture-only', 'PLUGIN_VERSION': '01.10.01.01'}
            def run(check=False):
                output = io.StringIO()
                with patch.dict('os.environ', env), patch('sys.argv', [str(SCRIPT), str(path)] + (['--check'] if check else [])), patch('os.chown'), contextlib.redirect_stdout(output):
                    runpy.run_path(str(SCRIPT), run_name='__main__')
                return output.getvalue().strip()
            self.assertEqual(run(True), 'changed')
            self.assertEqual(json.loads(path.read_text()), original)
            self.assertEqual(run(), 'changed')
            result = json.loads(path.read_text())
            self.assertEqual(result['app']['theme'], 'dark')
            self.assertEqual(result['local_machines']['other'], original['local_machines']['other'])
            self.assertEqual(run(True), 'unchanged')
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)


if __name__ == '__main__':
    unittest.main()
