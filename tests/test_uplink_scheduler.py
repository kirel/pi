"""Exercise the installed scheduler predicate and the scoped correction."""
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]

class SchedulerTest(unittest.TestCase):
    def test_incompatible_source_fails_before_writing(self):
        helper = ROOT / 'roles/monitoring/files/uplink-scheduler-fix.cjs'
        script = """
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const helper = fs.readFileSync(process.argv[1], 'utf8');
for (const version of ['2.5.3', '9.0.0']) {
 let writes = 0;
 const fakeFs = {readFileSync: () => 'unexpected upstream source',
                 copyFileSync: () => writes++, writeFileSync: () => writes++};
 assert.throws(() => vm.runInNewContext(helper, {
   require: name => name === 'fs' ? fakeFs :
     name === 'crypto' ? require('crypto') : {version}
 }), /Unsupported Kuma/);
 assert.equal(writes, 0);
}
"""
        subprocess.run(['node', '-e', script, str(helper)], check=True)

    def test_helper_installed_before_compose_and_server(self):
        import yaml
        tasks = yaml.safe_load((ROOT / 'roles/monitoring/tasks/main.yml').read_text())
        install = next(i for i, t in enumerate(tasks)
                       if t.get('ansible.builtin.copy', {}).get('src') == 'uplink-scheduler-fix.cjs')
        start = next(i for i, t in enumerate(tasks) if 'community.docker.docker_compose_v2' in t)
        self.assertLess(install, start)
        command = tasks[start]['community.docker.docker_compose_v2']['definition']['services']['uptime_kuma']['command']
        self.assertEqual(command, ['sh', '-ec', 'node /app/data/uplink-scheduler-fix.cjs && exec node server/server.js'])

    def test_down_push_age_and_unrelated_monitors(self):
        helper = (ROOT / 'roles/monitoring/files/uplink-scheduler-fix.cjs').read_text()
        before = helper.split("const before = '")[1].split("';")[0]
        after = helper.split("const after = '")[1].split("';")[0]
        script = """
const assert = require('assert');
const DOWN=0, UP=1;
const test = (predicate, name, status, age) => {
 const monitor = {name, isUpsideDown: () => false};
 const previousBeat={status}, msSinceLastBeat=age, beatInterval=900, bufferTime=1000;
 return function() {return eval(predicate + ' msSinceLastBeat > beatInterval * 1000 + bufferTime');}.call(monitor);
};
"""
        import json
        script += f"const before={json.dumps(before)}, after={json.dumps(after)};\n"
        script += """
assert(test(before, 'Uplink Throughput Probe', DOWN, 267000));
assert(!test(after, 'Uplink Throughput Probe', DOWN, 267000));
assert(!test(after, 'Uplink Throughput Probe', UP, 267000));
assert(test(after, 'Uplink Throughput Probe', DOWN, 902000));
assert(test(after, 'Uplink Throughput Probe', UP, 902000));
assert(test(after, 'Borgmatic Homelab', DOWN, 267000));
"""
        subprocess.run(['node', '-e', script], check=True)

if __name__ == '__main__':
    unittest.main()
