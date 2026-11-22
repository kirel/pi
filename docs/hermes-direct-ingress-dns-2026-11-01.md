# Hermes direct ingress and DNS: 2026-11-01

This checkpoint moves dashboard ingress to the hosts running Hermes and removes
the stale Pi resolver from all five cloud Docker agents. It does not move
Pocket ID or eliminate the NUC dependency of deliberately local services.

## DNS ownership and applied changes

- `group_vars/all/internal_dns.yml`: specific public resolver routes for n8n,
  the main Hermes dashboard, and the five Docker dashboard names. Existing
  LAN and broad private-domain routes remain unchanged.
- `roles/tailscale_dns/tasks/main.yml`: private backup before changing the map.
  The applied API plan contained exactly seven additions; verification checked
  preservation of unrelated entries. The same specific routes are live in the
  existing Dashserv split resolver.
- Main dashboard public A record points to the Hetzner Tailnet IP. Nele received
  one explicit `dashboard.nele` A record; no new wildcard was introduced.
  Existing public records for the other four Docker dashboards were retained.
  `cloud-dashboard-dns.yml` reconciles only the two added records.
- `group_vars/all/dns.yml`: main Hetzner host A record for Pi-hole.
  Main dashboard CNAME now points to that host; local dashboard CNAME points
  directly to AI Lab. `scripts/pihole_n8n_dns.py` now supports a small batch of
  existing CNAME changes plus explicit host records, avoiding multiple restarts.
- `group_vars/hetzner.yml`: cloud Hermes DNS is now MagicDNS followed by the
  existing public fallback, with the retired Pi removed.

The dashboard agent owns the matching `services.yml` metadata and the new
`hermes_dashboard_ingress` role/playbook. Main uses its existing Hetzner Caddy;
local uses the available Caddy image bound to the AI Lab LAN address. Neither
change publishes a dashboard on a public interface. Local has no new public
DNS record.

## Existing cloud Docker namespaces

Each Hermes agent and its Caddy share the network namespace of a Tailscale
sidecar. Correcting only the Hermes container would leave the old DNS list.
`scripts/hermes_cloud_dns_update.py` therefore updates one three-container
group at a time, preserving the exact images, environment, mounts and sidecar
state. It validates Compose and shared-namespace create requests first, and
restores the old running group if recreation fails.

The initial multipurpose pilot hit Docker create validation for inherited
hostname/exposed-port metadata and rolled back. The corrected helper omits
those explicit create fields for shared namespaces and inherits them from the
namespace/image. All five final groups passed image/environment/mount equality
checks. Only DNS and references to the replaced namespace changed. No image was
pulled or built, no provider/OAuth identity was reset, and no broad role was run.
The existing private Compose file has only the five sidecar DNS lists changed.

Old three-container groups remain stopped as immediate rollback checkpoints.
Do not start a retained sidecar alongside its replacement: they share the same
Tailscale state. Retire these stopped checkpoints deliberately before a future
broad Compose reconciliation, since they retain their original Compose labels.

## Live validation

For every agent (multipurpose, Anna, Sabine, Marian, Nele):

- Actual container resolver upstreams are MagicDNS and public DNS; the Pi is gone.
- Fresh normal-name resolution of remote LiteLLM and n8n returns Dashserv's
  Tailnet address.
- Remote LiteLLM liveliness and n8n readiness return HTTP200 from the container.

From the LAN, main and local dashboard normal hostnames return HTTP302 at the
new correct peers with certificate verification. Nele's newly resolved normal
hostname returns HTTP200 with certificate verification. These DNS/HTTP checks
are not proof of authenticated dashboard functionality; that is checked
separately by the dashboard agent. The local agent previously verified a real
password login and authenticated dashboard response.

No NUC, WAN, router or resolver outage was induced. A LAN client configured to
use only NUC DNS still needs an available resolver when the NUC is down; moving
the dashboard proxy does not repair that client resolver dependency. The
backup Pi was not repaired in this phase. Pocket ID remains local, and local
MCP connection startup/retry timing during an outage remains untested.

## Private rollback checkpoints

On the NUC:

- Tailnet split DNS before the seven additions:
  `/var/backups/tailscale-split-dns-no807kle.json`.
  Restore only the changed routes through a scoped API patch; do not overwrite
  an evolved entire map.
- Pi-hole container/config backup:
  `/var/backups/pihole-n8n-dns-20261101T221741Z`.
  Retained stopped container: `pihole-before-n8n-20261101t221741z`.

On Hetzner, each directory contains private container inspect data, the previous
Compose file, the stopped sidecar authentication state, and retained names:

- `/var/backups/hermes-dns-multipurpose-20261101T221813Z`
- `/var/backups/hermes-dns-anna-20261101T221916Z`
- `/var/backups/hermes-dns-sabine-20261101T221923Z`
- `/var/backups/hermes-dns-marian-20261101T221930Z`
- `/var/backups/hermes-dns-nele-20261101T221937Z`

To roll back a group: stop and remove the current Caddy/Hermes/sidecar containers
without deleting volumes; rename the three retained containers to their
original names; start sidecar, then Hermes and Caddy. Restore only that group's
old Compose DNS list. Existing mounted data is reused, not overwritten from an
old snapshot. New public DNS records can be removed explicitly; remove only the
seven new split-DNS exceptions if reverting this checkpoint. The original
private-zone routes were preserved throughout.

Final dashboard-agent follow-up: all five Docker dashboard normal hostnames
returned HTTP200 with valid TLS. Protected API probes returned HTTP401 without
authentication, confirming the login boundary remained in place. No known
password was available for these five, so authenticated user actions were not
tested or claimed. The main dashboard likewise has a working login route;
local's successful authenticated login is the separately verified exception.
