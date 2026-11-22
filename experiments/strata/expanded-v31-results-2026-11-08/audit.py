"""Independent completeness/transport audit, without changing any answer grade."""
import collections
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
rows=[json.loads(x) for x in (ROOT/'results.jsonl').read_text().splitlines()]
assert len(rows)==1056
quality=[r for r in rows if r['suite']!='speed']
assert len(quality)==1032
assert not any(r['result'].get('concurrent_request') for r in quality)
assert not any(r['result'].get('infrastructure_error') for r in quality)
ha=[r for r in rows if r['suite']=='ha']
errors=collections.Counter(e for r in ha for e in r['result']['unwanted_or_invalid_calls'])
# The HA simulator catches transport exceptions into the error list, including
# failures after a successful first turn. Do not silently score those as bad LLM
# answers. Any new, non-schema error needs explicit inspection before reporting.
known={'Unknown or missing argument','Unrequested action','Wrong argument type',
       'Invalid enum','No matching schema type','Out of range','No tool allowed for noise'}
assert set(errors)<=known,dict(errors)
assert all(r['result']['replies'] for r in ha)
protocol=json.loads((ROOT/'analysis-protocol.json').read_text())
assert all(hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h for f,h in protocol['sha256'].items())
result=dict(quality_trials=len(quality),speed_trials=len(rows)-len(quality),
    concurrent_requests=0,transport_failures=0,ha_error_classes=dict(errors),
    postprocessing_protocol_hashes_unchanged=True)
(ROOT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
