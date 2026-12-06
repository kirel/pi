"""One-time vault bootstrap, run only on AI Lab; never emits key material."""
import json
import pathlib
import subprocess as s
import tempfile

def run(args, **kw):
    return s.run(args, check=True, stdout=s.PIPE, stderr=s.PIPE, **kw).stdout

items = json.loads(run(['/usr/local/bin/op-sa', 'item', 'list', '--vault', 'homelab', '--format', 'json']))
for name in ('bambu', 'wangp'):
    title = f'hermes-{name}-ssh'
    if any(i['title'] == title for i in items):
        print(f'{title}: already exists')
        continue
    with tempfile.TemporaryDirectory() as d:
        key = pathlib.Path(d) / 'key'
        if name == 'wangp':
            key.write_bytes(run(['ssh', '-oBatchMode=yes', 'daniel@100.82.91.51', 'cat .ssh/id_ed25519_wangp_hermes']))
            key.chmod(0o600)
        else:
            run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', title, '-f', str(key)])
        public = run(['ssh-keygen', '-y', '-f', str(key)]).decode().strip()
        item = {'title': title, 'category': 'SECURE_NOTE', 'fields': [
            {'id': 'private_key', 'label': 'private_key', 'type': 'CONCEALED', 'value': key.read_text()},
            {'id': 'public_key', 'label': 'public_key', 'type': 'STRING', 'value': public}]}
        run(['/usr/local/bin/op-sa', 'item', 'create', '--vault', 'homelab', '--format', 'json'], input=json.dumps(item).encode())
        print(f'{title}: created')
