# Hermes dashboard over the mobile uplink

The mobile uplink provides IPv6; the LAN router tunnels IPv4 through Dashserv.
The NUC's own Tailscale connection to Hetzner is nested inside that tunnel.
Its outer IPv4 path reports MTU 1280, leaving insufficient room for full-size
inner Tailscale packets. Small pings work, while TLS and the default SSH key
exchange stall. The dashboard and Tailscale Serve work locally on Hetzner.

Verified from the NUC: the default TLS handshake timed out; limiting TCP MSS
to 1000 loaded the complete login page. ICMP payloads of 1172 bytes passed in
both directions, while 1200-byte payloads failed.

## Temporary workaround

`tailscale_router_hetzner_mtu_workaround: true` in `group_vars/homelab.yml`
enables `tailscale-hetzner-mtu.service` on the NUC. It reserves IPv4 routing
table 1052 and rule priority 5100 for the Hetzner Tailnet address only, with
MTU 1200 and advertised TCP MSS 1160. This leaves Tailscale-managed table 52
untouched. The service starts at boot and is wired to restart with tailscaled.
The route also applies to traffic forwarded through the NUC to this address;
other destinations and IPv6 are unaffected.

Deploy only this workaround:

```sh
uv run ansible-playbook setup.yml --tags tailscale-mtu --limit homelab
```

After retiring the nested mobile tunnel, set the variable to `false` and run
the same command. Stopping the service removes its rule and route. For immediate
runtime rollback: `systemctl stop tailscale-hetzner-mtu.service` on the NUC.

Validation: normal HTTPS through `hermes-baremetal.kirelabs.org/login` returned
200 after deployment; `/api/auth/me` returned 401 without credentials.
Stopping/starting the service verified cleanup and reapplication. No full
Tailscale restart, host reboot, or authenticated user session was tested.

## Cloud Docker dashboard sidecars (2026-11-01)

A separate fault affected the Docker agents' own Tailnet addresses after their
DNS rollout. Namespace IDs matched for each Sidecar/Hermes/Caddy group. All five
TLS handshakes succeeded from the Hetzner host, while NUC and Dashserv could open
TCP but timed out during TLS to four agents (Sabine succeeded). Restricting only
the diagnostic client's TCP MSS to 1160 made all five TLS handshakes succeed.

The existing Tailscale 1.98.8 sidecars use `userspace-networking`. Their netstack
uses `tstun.DefaultTUNMTU()`, which accepts `TS_DEBUG_MTU`:

- [versioned netstack source](https://github.com/tailscale/tailscale/blob/v1.98.8/wgengine/netstack/netstack.go#L367)
- [versioned MTU implementation](https://github.com/tailscale/tailscale/blob/v1.98.8/net/tstun/mtu.go)

The Hetzner-only `hermes_docker_tailscale_mtu` override now sets 1200 through the
sidecar environment template. The role default is zero (no override). This is a
limited userspace transport workaround, separate from the older NUC host route;
it does not alter routers, host routes, ACLs, authentication, or other sites.
The Multipurpose pilot restored normal TLS from both NUC and Dashserv, and its
Hermes container still reached remote LiteLLM readiness with HTTP 200.

Rollout used identical existing images and mounts, retained Tailscale identity
state, and recreated each sidecar plus its two namespace-dependent containers.
Private `/var/backups/hermes-mtu-<agent>-<timestamp>/` directories contain the prior
container definitions, env file and stopped sidecar state. Old containers remain
stopped under `*-before-mtu-*` through acceptance. To roll back, restore the prior
env file and namespace group together, then clear the site override. Do not mix
old/new namespace references or reset Tailscale identity. No image was built or
pulled, and no OAuth/application database was restored.

Final acceptance after dashboard startup: all five normal dashboard hostnames
returned HTTP 200 with certificate verification enabled, from both the NUC and
Dashserv. `/api/auth/me` returned HTTP 401 anonymously for every agent on both
hosts. Each Hermes container reached remote LiteLLM readiness with HTTP 200;
all three containers in each group shared the same network namespace. Dashboard
startup briefly returned HTTP 502 before port 9119 became ready. No authenticated
user action was claimed: these containers have no accessible known dashboard
password, and no session was forged from signing material.

## Cable-era recheck (2026-11-02)

The earlier cloud test did not record Dashserv's exit/subnet routing or outer
peer transport. It therefore does not establish that the November 1 failure
was independent of the home LTE path. Its observations above remain historical.

Fresh controlled pilot: Multipurpose returned anonymous HTTP 401 from Dashserv
and NUC with MTU 1200. Recreating its existing three-container namespace group
without TS_DEBUG_MTU, using identical images and mounts, produced verified TLS,
/login 200 and /api/auth/me 401 from both hosts after dashboard startup.
Dashserv initially reached the sidecar through DERP Frankfurt; after recreation
both clients reported direct 178.105.17.134:43322. Hetzner routes Dashserv's
77.90.42.61 through eth0 via 172.31.1.1, source 178.105.17.134. Dashserv has
individual Tailnet peer routes and its own public default route, not a home exit.
The sidecar has no selected exit and accept-routes is false. Thus this direct
cloud path bypasses home; the original fault's cause is not retrospectively proven.

All five cloud groups were then recreated without the override. Both clients
returned 200/401 for all five, with certificate validation enabled. Every group
has one shared live network namespace and unchanged images/mounts. Initial 502s
were dashboard startup, not TLS failures. No authenticated action was tested.
The site override was removed; the optional role default remains zero.

The retired NUC MTU units and their enabling templates/defaults were removed;
the tailscale-mtu tag now idempotently stops/disables/removes legacy units.
Tables 1052/1053 are empty. LAN NAT and local-LAN routing remain active.
Router reconciliation now only removes the obsolete native IPv6 exception,
while retaining independent Tailscale NAT and validating native IPv6 HTTPS.

Private cloud rollback directories: /var/backups/hermes-mtu-<agent>-20261102T*
contain original definitions, env and stopped Tailscale identity state; retained
*-before-mtu-* containers must be restored as a complete three-container group.
Do not restore application databases or mix namespace references. Local source
backup: /tmp/rollback-mtu-audit-20261102. Earlier router/NUC backups remain under
/root/rollback-cable-20261102. No images were pulled, no commit or push performed.
The test does not establish future DERP behavior or cover authenticated sessions.
