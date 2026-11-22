// Reconcile only the Ansible-owned maintenance; never remove monitors or history.
const fs = require('fs');
const { io } = require('/app/node_modules/socket.io-client');
const config = JSON.parse(fs.readFileSync(0, 'utf8'));
const socket = io('http://127.0.0.1:3001', { reconnection: false });
const deadline = setTimeout(() => { console.error('Kuma API timeout'); process.exit(1); }, 45000);
const call = (event, ...args) => new Promise((resolve, reject) => {
    socket.timeout(15000).emit(event, ...args, (error, result) => {
        if (error || !result?.ok) reject(new Error(`${event} failed`));
        else resolve(result);
    });
});
let monitors = {}, maintenances = {};
socket.on('monitorList', data => { monitors = data; });
socket.on('maintenanceList', data => { maintenances = data; });
socket.on('connect', async () => {
    try {
        await call('loginByToken', config.token);
        await call('getMonitorList');
        await call('getMaintenanceList');
        const title = 'Ansible: Nameserver Pi offline after move';
        const existing = Object.values(maintenances).find(m => m.title === title);
        const selected = config.names.map(name => {
            const matches = Object.values(monitors).filter(m => m.name === name);
            if (matches.length !== 1) throw new Error(`Expected one monitor: ${name}`);
            return { id: matches[0].id };
        });
        let changed = false;
        let id = existing?.id;
        if (!existing && config.enabled) {
            const result = await call('addMaintenance', {
                title, description: 'Pi deliberately offline. Disable monitoring_pi_maintenance after recovery.',
                strategy: 'manual', active: true, dateRange: [], intervalDay: 1,
                timezoneOption: 'UTC'
            });
            id = result.maintenanceID;
            changed = true;
        } else if (existing && existing.active !== config.enabled) {
            await call('editMaintenance', { ...existing, active: config.enabled });
            changed = true;
        }
        if (id) {
            const current = await call('getMonitorMaintenance', id);
            const ids = list => list.map(m => Number(m.id)).sort((a, b) => a - b).join(',');
            if (ids(current.monitors) !== ids(selected)) {
                await call('addMonitorMaintenance', id, selected);
                changed = true;
            }
        }
        console.log(`changed=${changed}`);
        clearTimeout(deadline);
        socket.disconnect();
    } catch (error) {
        console.error(error.message);
        process.exit(1);
    }
});
