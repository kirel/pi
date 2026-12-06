import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('browser_sync', Path(__file__).parents[1] / 'roles/bambu_printer/files/sync-browser-password.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_revision_sync_and_failed_read_preserves_runtime(tmp_path):
    target = tmp_path / 'browser'
    reference = 'op://homelab/test-item/password'
    metadata = json.dumps([{'id': 'test-item', 'version': 1}]).encode()
    with patch.object(module, 'op', side_effect=[metadata, b'test-password']) as command:
        assert module.sync(reference, target)
        assert command.call_args.args == ('read', reference, '--no-newline')
    assert target.stat().st_mode & 0o777 == 0o600
    with patch.object(module, 'op', return_value=metadata) as command, patch.object(module.os, 'chown'):
        assert not module.sync(reference, target)
        assert command.call_count == 1
    newer = json.dumps([{'id': 'test-item', 'version': 2}]).encode()
    with patch.object(module, 'op', side_effect=[newer, RuntimeError('unavailable')]):
        try:
            module.sync(reference, target)
        except RuntimeError:
            pass
        else:
            raise AssertionError('Expected failure')
    assert target.read_bytes() == b'test-password'
    assert json.loads(target.with_name('browser.op-revision').read_bytes()) == [reference, 1]
