// Credentials stay on the cloud host and are never printed or passed in argv.
const fs = require('fs');
const crypto = require('crypto');
const { io } = require('/app/node_modules/socket.io-client');
const path = '/app/data/ansible-credentials.json';
if (!fs.existsSync(path)) {
    fs.writeFileSync(path, JSON.stringify({ username: 'ansible-admin', password: crypto.randomBytes(36).toString('base64url') }), { mode: 0o600, flag: 'wx' });
}
const credentials = JSON.parse(fs.readFileSync(path, 'utf8'));
const socket = io(`http://${process.env.UPTIME_KUMA_HOST}:${process.env.UPTIME_KUMA_PORT}`,  { reconnection: false });
const deadline = setTimeout(() => { console.error('Kuma bootstrap timeout'); process.exit(1); }, 45000);
function emit(event, ...args) {
    return new Promise((resolve, reject) => socket.timeout(15000).emit(event, ...args,
        (error, result) => error ? reject(error) : resolve(result)));
}
socket.on('connect', async () => {
    try {
        if (await emit('needSetup')) {
            if (!(await emit('setup', credentials.username, credentials.password)).ok) throw new Error('Setup failed');
        }
        let result = credentials.token ? await emit('loginByToken', credentials.token) : null;
        if (!result?.ok) {
            result = await emit('login', { ...credentials, token: '', remember: true });
            if (!result.ok || !result.token) throw new Error('Login failed');
            credentials.token = result.token;
            fs.writeFileSync(path, JSON.stringify(credentials), { mode: 0o600 });
            console.log('changed=true');
        } else console.log('changed=false');
        clearTimeout(deadline);
        socket.disconnect();
    } catch (error) { console.error(error.message); process.exit(1); }
});
