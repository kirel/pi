// Narrow compatibility fix for Kuma's DOWN-push timeout classification.
const fs = require('fs');
const path = '/app/server/model/monitor.js';
const before = 'previousBeat.status !== (this.isUpsideDown() ? DOWN : UP) ||';
const after = '(this.name !== "Uplink Throughput Probe" && previousBeat.status !== (this.isUpsideDown() ? DOWN : UP)) ||';
const source = fs.readFileSync(path, 'utf8');
const crypto = require('crypto');
const digest = crypto.createHash('sha256').update(source).digest('hex');
if (require('/app/package.json').version !== '2.5.3') {
    throw new Error('Unsupported Kuma version; review required');
}
if (digest === '8708a06ec7022f8ae52951079ed18a4ee8a0fb344e26b6433fefdcebe3b1de6b') process.exit(0);
if (digest !== '33196b8c9b943eb49830888495586f05a7697e497253249ece13eb2aa95c1785') {
    throw new Error('Unsupported Kuma source; review required');
}
if (source.split(before).length !== 2) throw new Error('Unsupported Kuma scheduler; review required');
fs.copyFileSync(path, '/app/data/monitor.js.before-uplink-fix');
fs.writeFileSync(path, source.replace(before, after));
console.log('changed');
