"""Use the existing quality harness with the bounded, paired long-context set."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
import evaluate_flash_quality as quality

original_long_cases = quality.long_cases

def selected_long_cases(corpus):
    ids = {'long-16384-0', 'long-16384-1', 'long-16384-2',
           'long-65536-0', 'long-128000-1'}
    cases = [c for c in original_long_cases(corpus) if c['id'] in ids]
    assert {c['id'] for c in cases} == ids
    return cases

quality.long_cases = selected_long_cases
if __name__ == '__main__':
    quality.main()
