"""Select existing routes without rewriting provider credentials or model IDs."""
import copy

import yaml


def local_model_names(models, extras=()):
    names = list(extras)
    for model in models:
        if model.get('enabled', True):
            names.append(model['alias'])
            names.extend(model['alias'] + '-' + variant for variant in model.get('variants', {}))
    return names


def partition_models(config, site, local_names):
    if site not in ('all', 'local', 'remote'):
        raise ValueError('Unknown model site')
    result = copy.deepcopy(config)
    if site == 'all':
        return result
    local = set(local_names)
    selected = [m for m in config['model_list']
                if (m['model_name'] in local) == (site == 'local')]
    if not selected:
        raise ValueError('Refusing an empty model catalog')
    result['model_list'] = selected
    router = result.setdefault('router_settings', {})
    aliases = router.get('model_group_alias', {})
    def is_local(target, seen=()):
        if target in seen:
            raise ValueError('Cyclic model alias')
        return is_local(aliases[target], (*seen, target)) if target in aliases else target in local
    router['model_group_alias'] = {name: target for name, target in aliases.items()
                                   if is_local(target) == (site == 'local')}
    allowed = {m['model_name'] for m in selected} | set(router['model_group_alias'])
    for field in ('fallbacks', 'context_window_fallbacks', 'content_policy_fallbacks'):
        if field in router:
            router[field] = [{source: [target for target in targets if target in allowed]}
                             for fallback in router[field] for source, targets in fallback.items()
                             if source in allowed and any(target in allowed for target in targets)]
    if site == 'local':
        # No provider default or wildcard can bypass the explicit local catalog.
        for field in ('default_fallbacks', 'default_model'):
            router.pop(field, None)
        general = result.get('general_settings', {})
        if general.get('infer_model_from_keys'):
            raise ValueError('Implicit provider routing requires separate review')
    else:
        general = result.get('general_settings', {})
        if 'pass_through_endpoints' in general:
            general['pass_through_endpoints'] = [route for route in general['pass_through_endpoints']
                if route.get('path') not in ('/v1/audio/speech/stream', '/v1/audio/voices')]
    return result


def config_for_site(rendered, site, local_names):
    if site == 'all':
        return rendered
    return yaml.safe_dump(partition_models(yaml.safe_load(rendered), site, local_names), sort_keys=False)


class FilterModule:
    def filters(self):
        return {'litellm_local_model_names': local_model_names,
                'litellm_config_for_site': config_for_site}


def main():
    # The same selector can migrate an independent snapshot without rendering secrets from another host.
    import argparse
    import json
    import os
    from pathlib import Path
    import sys
    import tempfile

    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    parser.add_argument('--site', choices=['local', 'remote'], required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    local_names = json.load(sys.stdin)
    path = Path(args.config)
    original = path.read_bytes()
    config = yaml.safe_load(original)
    desired = partition_models(config, args.site, local_names)
    changed = desired != config
    report = {'changed': changed, 'applied': False, 'site': args.site,
              'models': [m['model_name'] for m in desired['model_list']],
              'aliases': list(desired.get('router_settings', {}).get('model_group_alias', {}))}
    if changed and args.apply:
        rendered = yaml.safe_dump(desired, sort_keys=False).encode()
        assert yaml.safe_load(rendered) == desired
        metadata = path.stat()
        fd, backup = tempfile.mkstemp(prefix='config.before-model-site-', suffix='.yaml', dir=path.parent)
        with os.fdopen(fd, 'wb') as output:
            output.write(original)
        fd, temporary = tempfile.mkstemp(prefix='.model-site-', dir=path.parent)
        try:
            with os.fdopen(fd, 'wb') as output:
                os.fchmod(output.fileno(), metadata.st_mode & 0o777)
                os.fchown(output.fileno(), metadata.st_uid, metadata.st_gid)
                output.write(rendered)
                output.flush()
                os.fsync(output.fileno())
            if path.read_bytes() != original:
                raise RuntimeError('Concurrent gateway config edit')
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        report.update(applied=True, backup=backup)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
