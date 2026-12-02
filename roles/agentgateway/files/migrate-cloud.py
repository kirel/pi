"""Migrate the remaining CPA route while preserving unrelated UI settings."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile

import yaml


def migrate(config, base_url, models):
    updated = copy.deepcopy(config)
    updated['llm']['models'] = [
        model for model in updated['llm']['models']
        if not (model['name'] == 'gemini-3.8-flash-high-cpa'
                and model['provider'].get('reference') in ('cpa', 'remote-litellm')
                and model['params']['model'] in ('gemini-3.8-flash-high', 'gemini-3.8-flash-high-cpa'))
    ]
    providers = updated['llm']['providers']
    legacy = [p for p in providers if p['name'] == 'cpa']
    if not legacy:
        assert '$CPA_API_KEY' not in json.dumps(updated), 'Review other CPA credential consumers'
        return updated
    assert len(legacy) == 1 and not any(p['name'] == 'remote-litellm' for p in providers)
    provider = legacy[0]
    assert provider['params']['baseUrl'] == 'http://192.168.50.5:8317/v1'
    assert provider['params']['apiKey'] == '$CPA_API_KEY'
    routes = [m for m in updated['llm']['models'] if m['provider'].get('reference') == 'cpa']
    assert {m['name'] for m in routes} == set(models), 'Review additional or missing CPA consumers'
    assert all(m['params']['model'] == m['name'].removesuffix('-cpa') for m in routes)
    provider['name'] = 'remote-litellm'
    provider['params'].update(baseUrl=base_url, apiKey='$LITELLM_API_KEY')
    for model in routes:
        model['provider']['reference'] = 'remote-litellm'
        model['params']['model'] = model['name']
    assert '$CPA_API_KEY' not in json.dumps(updated), 'Review other CPA credential consumers'
    return updated


if __name__ == '__main__':
    path = Path(sys.argv[1])
    desired = json.load(sys.stdin)
    original = path.read_text()
    config = yaml.safe_load(original)
    updated = migrate(config, desired['base_url'], desired['models'])
    if updated == config:
        print('OK')
    elif '--check' in sys.argv[2:]:
        print('CHANGED')
    else:
        fd, backup = tempfile.mkstemp(prefix='config.pre-remote-', suffix='.yaml', dir=path.parent)
        with os.fdopen(fd, 'w') as output:
            output.write(original)
        rendered = yaml.safe_dump(updated, sort_keys=False)
        assert yaml.safe_load(rendered) == updated
        metadata = path.stat()
        fd, temporary = tempfile.mkstemp(prefix='.config-', dir=path.parent)
        with os.fdopen(fd, 'w') as output:
            output.write(rendered)
        os.chmod(temporary, metadata.st_mode & 0o777)
        os.chown(temporary, metadata.st_uid, metadata.st_gid)
        os.replace(temporary, path)
        print('CHANGED')
