"""Seed one LAN binding without exposing its access code or replacing other settings."""
import json
import os
from pathlib import Path
import sys
import tempfile

path = Path(sys.argv[1])
config = json.loads(path.read_text()) if path.exists() else {}
serial = os.environ['PRINTER_SERIAL']
expected = dict(dev_name='P1S', dev_ip=os.environ['PRINTER_HOST'], printer_type='C11', printer_agent_id='bbl')
current = config.get('local_machines', {}).get(serial, {})
app = config.setdefault('app', {})
changed = (any(current.get(k) != v for k, v in expected.items()) or not current.get('access_code')
           or app.get('installed_networking') is not True or app.get('network_plugin_version') != os.environ['PLUGIN_VERSION'])
if '--check' not in sys.argv and changed:
    if path.exists():
        backup = path.with_suffix('.conf.before-lan')
        if not backup.exists():
            with open(backup, 'xb') as f:
                os.chmod(backup, 0o600)
                f.write(path.read_bytes())
    current.update(expected)
    current['access_code'] = os.environ['PRINTER_TOKEN']
    config.setdefault('local_machines', {})[serial] = current
    config.setdefault('last_selected_machine', {})['bbl'] = serial
    app['installed_networking'] = True
    app['network_plugin_version'] = os.environ['PLUGIN_VERSION']
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(fd, 'w') as f:
        json.dump(config, f, indent=2)
    os.chown(temporary, 1000, 1000)
    os.replace(temporary, path)
print('changed' if changed else 'unchanged')
