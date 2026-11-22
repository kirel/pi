"""Reconcile one Qwen backend and its existing gateway variants; preserve all other state."""
import copy

def reconcile(swap, gateway, model):
    new_swap, new_gateway = copy.deepcopy(swap), copy.deepcopy(gateway)
    name = model['alias']
    assert name in swap['models'], 'Expected existing Qwen backend'
    new_swap['models'][name]['cmd'] = model['cmd'] + '\n'
    new_swap['models'][name]['cmdStop'] = model['cmd_stop'] + '\n'
    expected = {name} | {name + '-' + v for v in model.get('variants', {})}
    found = []
    for item in new_gateway['model_list']:
        if item['model_name'] not in expected:
            continue
        found.append(item['model_name'])
        item['litellm_params']['use_chat_completions_api'] = model['use_chat_completions_api']
        info = item.setdefault('model_info', {})
        for field in ('context_window', 'max_context_tokens', 'max_input_tokens'):
            info[field] = int(model['context_window'])
    assert set(found) == expected and len(found) == len(expected), 'Expected one existing route per variant'
    return new_swap, new_gateway

def main():
    import hashlib, json, os, pathlib, sys, tempfile, time
    import yaml
    args = json.load(sys.stdin)
    paths = [pathlib.Path(args['swap_config']), pathlib.Path(args['gateway_config'])]
    originals = [p.read_bytes() for p in paths]
    configs = [yaml.safe_load(x) for x in originals]
    desired = reconcile(*configs, args['model'])
    changed = [old != new for old, new in zip(configs, desired)]
    report = {'changed': any(changed), 'swap_changed': changed[0], 'gateway_changed': changed[1], 'backups': []}
    if args['apply']:
        report['applied_at'] = time.time()
        rendered = [yaml.safe_dump(x, sort_keys=False, width=1000).encode() for x in desired]
        assert all(yaml.safe_load(b) == d for b, d in zip(rendered, desired))
        assert all(p.read_bytes() == b for p, b in zip(paths, originals)), 'Concurrent configuration edit'
        # Gateway first. The in-place swap write preserves its existing Docker file bind mount.
        for i in [1, 0]:
            if not changed[i]:
                continue
            path = paths[i]
            fd, backup = tempfile.mkstemp(prefix=path.name + '.before-hyperqwen-', dir=path.parent)
            with os.fdopen(fd, 'wb') as out:
                out.write(originals[i])
            report['backups'].append(backup)
            fd = os.open(path, os.O_WRONLY)
            try:
                assert os.write(fd, rendered[i]) == len(rendered[i])
                os.ftruncate(fd, len(rendered[i])); os.fsync(fd)
            finally:
                os.close(fd)
    print(json.dumps(report))

if __name__ == '__main__':
    main()
