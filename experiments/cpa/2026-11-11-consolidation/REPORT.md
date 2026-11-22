# CPA consolidation — 2026-11-11

Completed: the active subscription proxy, its management UI and Usage Keeper now
live on Dashserv. The two obsolete NUC containers are retired. Persistent local
state is retained for rollback.

## Normal endpoints

- `https://cpa.kirelabs.org/` redirects browser navigation to `/management.html`.
- `https://cpa-usage.kirelabs.org/` serves the migrated Usage Keeper.
- Both names resolve to the existing Dashserv Tailnet address from LAN, Dashserv
  and the external Hetzner host. HTTPS returned 200 from LAN and Hetzner.
- Regfish manages only these two new A records; local Pi-hole CNAMEs now target
  Dashserv. Tailscale split-DNS exceptions and Dashserv split DNS are reconciled.
- Existing NUC Caddy remains a compatible path for cached old DNS answers, now
  forwarding to the remote services rather than to local CPA.
- CPA's new direct listener and Keeper's listener bind only to the Tailnet IP.
  Caddy retains its existing Tailnet peer restriction for these hostnames.
  A public-IP probe timed out; no public-access success is claimed.

## Authentication and state

Only the newly added native Claude OAuth credential was copied from the NUC
into Remote-CPA, via a private SSH stream. Existing remote credentials were not
replaced. The imported credential uses native prefix `claude-pro` and has no paid
API-key field. No credentials, callback codes or auth-file contents were printed.
The remote management catalog now contains all five original provider classes,
including Claude and the four requested exact model IDs.

The Keeper source was stopped, then SQLite's supported backup API produced a
consistent private transfer. Remote `PRAGMA quick_check` returned `ok`.
Every source event ID is preserved in the destination: 35,729 usage events,
8,077 archived events and 490 error events. Remote ingestion has already added
new events (35,864 usage / 491 errors at the initial readback); equality of live
row counts is therefore not expected. `history-preservation.json` records the
independent source-ID subset verification without exposing event data.
The original database, WAL, config and auth directories remain on the NUC.

Through the normal HTTPS hostname, using the existing password privately:
Keeper login HTTP 204; authenticated session HTTP 200; authenticated history
API (`/api/v1/usage/overview?range=today`) HTTP 200.
CPA authenticated management HTTP 200; unauthenticated management HTTP 401.
This verifies authentication, not merely a login-page response.

## Monitoring and services

Quota monitors 19 and 44 retain their identities and now use the normal remote
HTTPS management URL; both have fresh green heartbeats. Retired local Docker
monitors were replaced by native AutoKuma HTTP monitors 70 (Keeper) and 71 (CPA),
also with fresh green heartbeats. Evidence timestamps are in `local-after.json`.
Homepage now uses static service-catalog entries for both URLs.

Remote CPA and Caddy were each recreated once with their existing images to
publish the Tailnet listener and correct bind mounts / Docker hostname aliases.
Keeper runs the same pinned version as the retired source. Remote LiteLLM,
PostgreSQL, Redis and n8n container IDs and start times are unchanged.
No Hermes service or default model was changed.

## Source ownership

- `group_vars/all/services.yml`: CPA/keeper service targets, ingress, DNS and Homepage.
- `group_vars/all/internal_dns.yml`, `group_vars/dashserv.yml`: DNS ownership.
- `group_vars/all/llms.yml`: old CPA routes now reference the remote Docker service,
  matching the already running Remote LiteLLM mappings.
- `roles/monitoring/defaults/main.yml`: remote quota URLs and HTTP health monitors.
- `roles/litellm_remote/templates/Caddyfile.j2`: management-root redirect.
- `roles/litellm_remote/templates/cpa-keeper.yml.j2`: native Keeper deployment.
- `cpa-consolidate.yml`: scoped remote deployment with current images.
- `cpa-dns.yml`: only the two CPA DNS declarations.
- `roles/cpa/tasks/main.yml`, `active.yml`, defaults and `group_vars/homelab.yml`:
  retain the original deployment path but declare the NUC instance retired.

No unrelated dirty changes were reverted or committed. Public DNS did not purge
undeclared records. The inactive backup Nameserver Pi was unreachable; active
NUC Pi-hole was reconciled successfully. The Pi remains intentionally excluded
from active resolver membership.

Syntax checks (`setup.yml`, `cpa-consolidate.yml`), Python compilation and
`git diff --check` pass. Repeat remote consolidation and local retirement both
report `changed=0`. The DNS re-check is converged.

## Reproduce

From repository root:

```bash
uv run ansible-playbook cpa-consolidate.yml
uv run ansible-playbook cpa-dns.yml --check
uv run ansible-playbook setup.yml --tags cpa --limit homelab
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no daniel@77.90.42.61 'sudo python3 -' < experiments/cpa/2026-11-11-consolidation/check-remote.py
```

`check-remote.py` consumes the existing runtime credentials only inside its
process and prints sanitized status, aggregate history counts and container IDs.
The export/import scripts are one-time maintenance evidence; they do not create
a permanent credential-sync service. Never run an export into a terminal or log;
its binary stream contains private credentials or SQLite state.

## Rollback

NUC root-only snapshot: `/home/nuc/config/cpa/retirement-20261111` contains original
container inspections, config and auth backup. Original persistent directories
are still present. A targeted rollback can redeploy the old role with
`-e cpa_enabled=true -e cpa_image=eceasy/cli-proxy-api:v8.0.7` only on homelab,
after first stopping the remote Keeper writer and resolving OAuth refresh state.
Do not start two Keeper consumers against the same usage queue.

Remote root-only pre-import snapshot:
`/opt/litellm-remote/cpa-consolidation-jug89655`.
Private Compose-before-listener and Caddy template backups remain under
`/opt/litellm-remote`; inspect them privately and restore only this change's
ports/aliases/ingress if rollback is needed. Reverse the two service DNS targets
and corresponding split-DNS exceptions, then reconcile Caddy + Pi-hole and the
two scoped Regfish records. No DB or full-stack restore is required.

## Original model work — separate status

The earlier claim that Daniel still needed to log in was incorrect for the NUC:
the OAuth login had already succeeded there. That login is now available remotely;
no new login is needed for this migration.

Direct native account-prefixed requests through Remote-CPA produced:

- `claude-pro/claude-sonnet-5-5`: HTTP 200, returned `claude-sonnet-5-5`, `OK`.
- `claude-pro/claude-haiku-5-5`: HTTP 200, returned `claude-haiku-5-5`, `OK`.
- `claude-pro/claude-opus-5-5`: HTTP 200, returned `claude-opus-5-5`, `OK`.
- `claude-pro/claude-fable-5-2`: HTTP 502; no successful Fable result claimed.

The four public Pro routes are still deliberately absent from LiteLLM pending
complete isolation of its pre-existing wildcard client/team paths. The earlier
Gemini routes/grants and family denial evidence remain unchanged. This report
marks CPA consolidation complete, not the original four-model ACL rollout.
