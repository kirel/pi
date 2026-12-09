#!/usr/bin/env python3
"""Read historical benchmark values without scheduling inference."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', help='Filter registry by model name')
    parser.add_argument('--run', help='Read one original summary by registry ID')
    parser.add_argument('--section', help='Dot-separated summary key, with --run')
    args = parser.parse_args()
    registry = json.loads((ROOT / 'experiments/local-model-benchmarks.json').read_text())
    runs = registry['runs']
    if args.run:
        matches = [r for r in runs if r['id'] == args.run]
        if not matches:
            parser.error('Unknown run ID')
        value = json.loads((ROOT / matches[0]['summary']).read_text())
        for key in args.section.split('.') if args.section else []:
            if not isinstance(value, dict) or key not in value:
                parser.error(f'Summary has no key: {key}')
            value = value[key]
    else:
        if args.section:
            parser.error('--section requires --run')
        value = [r for r in runs if not args.model or args.model.lower() in r['model'].lower()]
    print(json.dumps(value, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
