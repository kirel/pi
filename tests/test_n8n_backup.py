import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "n8n_backup", Path(__file__).parents[1] / "roles/n8n/files/backup.py")
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)


class BackupSafety(unittest.TestCase):
    def test_copy_failure_always_resumes_container(self):
        info = [{"State": {"Running": True, "Paused": False},
                 "Mounts": [{"Destination": "/home/node/.n8n", "Source": "/source"}]}]
        calls = []

        def run(argv, **kwargs):
            calls.append(argv)
            if argv[0] == "cp":
                raise subprocess.CalledProcessError(1, argv)

        with tempfile.TemporaryDirectory() as directory:
            with patch.object(backup.subprocess, "check_output",
                              return_value=json.dumps(info)), patch.object(
                                  backup.subprocess, "run", side_effect=run):
                with self.assertRaises(subprocess.CalledProcessError):
                    backup.backup(Path(directory))
        self.assertEqual(calls[-1], ["docker", "unpause", "n8n"])

    def test_refuses_already_paused_container(self):
        info = [{"State": {"Running": True, "Paused": True}}]
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(backup.subprocess, "check_output",
                              return_value=json.dumps(info)), patch.object(
                                  backup.subprocess, "run") as run:
                with self.assertRaises(AssertionError):
                    backup.backup(Path(directory))
                run.assert_not_called()
