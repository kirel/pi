#!/usr/bin/env python3
"""Run with uv from repository root; consume the declared bare-metal key privately."""
import importlib.util
import json
from pathlib import Path
from ansible.parsing.dataloader import DataLoader
from ansible.parsing.vault import VaultSecret, VaultSecretsContext
secrets = [('default', VaultSecret(Path('.vault_pass').read_bytes().strip()))]
VaultSecretsContext.initialize(VaultSecretsContext(secrets))
loader = DataLoader()
loader.set_vault_secrets(secrets)
root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('accept', root / 'accept-consumer.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
results = []
for alias, file, field in [('hermes', 'hermes_baremetal_secrets.yml', 'vault_hermes_baremetal_litellm_api_key'),
                           ('mealie', 'mealie_secrets.yml', 'vault_mealie_litellm_api_key')]:
    data = loader.load_from_file('group_vars/all/' + file)
    result = module.check(alias, str(data[field]).strip(), alias == 'mealie')
    results.append(result)
print(json.dumps(results, indent=2))
assert all(t['http'] == 403 for c in results if c['client'] == 'mealie' for t in c['tests'])
