// Read the named monitor and provision a missing push token only. Keep credentials on
// the remote host: stdin -> API -> private mounted file; never stdout or argv.
const fs = require('fs');
const { io } = require('/app/node_modules/socket.io-client');
const config = JSON.parse(fs.readFileSync(0, 'utf8'));
const destination = '/app/data/uplink-probe.curl';
const socket = io('http://127.0.0.1:3001', { reconnection: false });
const deadline = setTimeout(() => { console.error('Kuma API timeout'); process.exit(1); }, 45000);
const call = (event, ...args) => new Promise((resolve, reject) => {
    socket.timeout(15000).emit(event, ...args, (error, result) => {
        if (error || !result?.ok) reject(new Error('Kuma request failed'));
        else resolve(result);
    });
});
let monitors = {};
socket.on('monitorList', data => { monitors = data; });
socket.on('connect', async () => {
    try {
        await call('loginByToken', config.token);
        await call('getMonitorList');
        const matches = Object.values(monitors).filter(m => m.name === 'Uplink Throughput Probe');
        if (matches.length !== 1 || matches[0].type !== 'push') throw new Error('Expected one push monitor');
        const result = await call('getMonitor', matches[0].id);
        if (result.monitor?.type !== 'push') throw new Error('Expected one push monitor');
        let token = result.monitor.pushToken;
        // AutoKuma can create a push monitor without a token. Provision only that
        // missing field, preserving all monitor settings and any existing token.
        if (!token) {
            token = require('crypto').randomBytes(24).toString('hex');
            await call('editMonitor', { ...result.monitor, pushToken: token });
        }
        if (typeof token !== 'string') throw new Error('Missing push token');
        // Loopback only: no WAN, proxy, DNS or user-facing credential dependency.
        const content = `url = "http://127.0.0.1:3001/api/push/${encodeURIComponent(token)}"\n`;
        fs.writeFileSync(destination, content, { mode: 0o600 });
        fs.chmodSync(destination, 0o600);
        console.log('Push configuration staged locally');
        clearTimeout(deadline);
        socket.disconnect();
    } catch (error) {
        // Only our own static validation errors are safe to expose. Filesystem
        // and library exceptions are redacted because they can contain data.
        const safe = ['Kuma request failed', 'Expected one push monitor', 'Missing push token'];
        console.error(safe.includes(error.message) ? error.message : 'Unable to stage push configuration');
        process.exit(1);
    }
});
