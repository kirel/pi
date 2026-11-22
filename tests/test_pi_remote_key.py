"""Guard ownership and idempotency without real credentials or network access."""
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

spec = importlib.util.spec_from_file_location('backend', Path(__file__).parents[1] / 'scripts/pi_remote_key_backend.py')
backend = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backend)


class PersonalKeyTest(unittest.TestCase):
    def execute(self, owner='daniel'):
        desired = {'key_alias': 'pi-remote', 'user_id': 'daniel', 'team_id': 'personal',
                   'models': ['cloud-chat'], 'allowed_routes': ['/v1/models']}
        calls = []

        def response(request, **kwargs):
            path = request.full_url.split(':4000')[1]
            calls.append((path, request.get_method()))
            if path.startswith('/key/list?key_alias=pi-remote'):
                value = {'keys': [desired]}
            elif path.startswith('/key/list?key_alias=hermes'):
                value = {'keys': [{'key_alias': 'hermes', 'user_id': owner, 'team_id': 'personal'}]}
            elif path.startswith('/key/info?'):
                value = {'info': desired}
            elif path == '/v1/models':
                value = {'data': [{'id': 'cloud-chat'}]}
            elif path in ['/key/list', '/mcp/']:
                raise HTTPError(path, 403, 'denied', {}, None)
            else:
                raise AssertionError('Unexpected mutation')
            return io.StringIO(json.dumps(value))

        with (patch('builtins.open', return_value=io.StringIO('general_settings:\n  master_key: test-only')),
             patch.object(backend.sys, 'stdin', io.StringIO(json.dumps({'action': 'apply', 'desired': desired, 'key': 'test-only'}))),
             patch.object(backend.urllib.request, 'urlopen', side_effect=response),
             patch.object(backend.sys, 'stdout', io.StringIO())):
            backend.main()
        self.assertTrue(all(method == 'GET' for _, method in calls))

    def test_existing_key_is_not_rotated(self):
        self.execute()

    def test_wrong_owner_refused(self):
        with self.assertRaises(AssertionError):
            self.execute(owner='another-user')
