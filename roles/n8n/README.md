# n8n

The role preserves the imported n8n 2.4.2 image by immutable image ID. It does not
pull or rebuild unless explicitly enabled. The destination must already contain
the original database and encryption configuration; empty bootstrap is refused.

Dashserv is enabled and the retained NUC source is disabled. Change these host
flags only during a coordinated cutover, after an isolated restore and network
check. The disabled role retains the container and data, stops it and sets its
restart policy to no. Never enable both hosts.

Docker's containerd image store on Dashserv identifies the image by its OCI
manifest digest; the source uses its configuration digest. The original
configuration and all seven filesystem layers were verified identical. The
importable recovery archive includes a tag so both stores can register it.

Dashserv binds its backend only to its Tailnet address. The NUC Caddy remains
the HTTPS entrance for n8n.kirelabs.org; existing callbacks and MCP URLs remain.
The source's ordinary Caddy restart handler must not be invoked for cutover:
validate and reload Caddy explicitly instead.

The target role installs a nightly full backup timer. It briefly pauses n8n
while copying all three mounts, always resumes it on copy failure, checks SQLite
including copied WAL, and stores root-only archives under /var/backups/n8n.
No automatic backup deletion is configured. Monitor available disk space.
The NUC fetches the latest completed archive with a dedicated forced-command SSH
key into /home/nuc/config/n8n-dashserv-backup. The existing encrypted Borg backup
includes these archives without excluding their embedded node_modules or volumes.
Fetch failures retain previous copies; source and destination timers are separate.
The imported image archive is also retained in the NUC Borg source; recovery
does not depend on a mutable image tag or a registry download. The directly
importable archive is `image-importable-2.4.2.tar.gz` in that backup directory.

After any writes on the target, rollback requires its current state, not the
pre-migration archive. Stop the target before transferring current state back,
then restore source routing and enable only the source. Never overwrite newer
credentials, OAuth refresh state, workflow data, or executions with an old copy.

Validation includes version, workflow IDs and active flags, authenticated API,
and read-only shopping_snapshot through the existing gateway and local client.
Do not run shopping_apply as a migration test.

Migration acceptance, 2026-10-30 (UTC):

- Source stopped cleanly at 17:37:09 with exit 0 and restart policy `no`.
  Caddy switched at 17:40:59, approximately 3 minutes 50 seconds later.
  Its container start timestamp remained 2026-10-28T11:17:40Z.
- Destination: n8n 2.4.2, five activated workflows, zero container restarts,
  only `100.121.44.75:5678` published. No image pull or build occurred.
- Original image configuration digest:
  `sha256:3a2d9139c7c7889f2eaf6293b122944a8c0dc5dad2da7971e436c6a92b664084`.
  Imported OCI manifest digest:
  `sha256:624bbeb5e3e3d254db7216af4928156b865113a75e4268643d6c0758155c1d91`.
  Both digests and all seven layers were verified against the original archive.
- Isolated restore: network `none`, all triggers disabled, health 200,
  credential decryption successful. The untouched source database was retained;
  the transfer copy was compacted and every table compared for logical equality.
- Final restore and authenticated API: identical 22 workflow IDs and active
  flags, 5 active and 17 inactive. HTTPS readiness 200; API with existing key
  200; API without key 401.
- Real `shopping-shopping_snapshot` from the existing `hermes-local` container
  through `https://litellm.kirelabs.org/mcp/`: HTTP 200, no RPC/tool error,
  5.22 seconds. No shopping write tool was called and no payload was printed.
- Live Caddy diff was exactly one upstream replacement. Pi-hole still returns
  `n8n.kirelabs.org,homelab-nuc.lan`; its rendered DNS data does not depend on
  the service backend target, so no Pi-hole restart or broad apply was needed.
- Kuma's retained `n8n HTTP` monitor reported status 1 at 17:41:45.
  Target startup logs showed five activated workflows, readiness, and no fatal
  or credential-decryption error. Existing image/runtime warning categories
  include Python runner availability and the preserved Node TLS setting.
- Available RAM (MiB): NUC 2886 → 7264; Dashserv 29390 → 29232.
  Used swap (MiB): NUC 1955 → 1823; Dashserv 0 → 0.
  Container RAM: source 4.309 GiB before shutdown; destination 354.2 MiB after
  startup and the shopping test. The fresh-process value is not a long-term
  memory-use forecast.
- Dashserv's previously running containers retained their IDs/start times.
  On NUC, the comparison also observed a `byparr` restart at 17:28:50, before
  cutover; it was not restarted by this deployment and its cause was not
  investigated. Caddy, Pi-hole and the other compared NUC containers retained
  their start times. Unrelated dirty repository work was preserved.
- Tests: two backup failure-safety tests passed; YAML/Ansible syntax and
  `git diff --check` passed. Final scoped Ansible check: both hosts
  `changed=0`, `failed=0`. No commit or push was performed.

Recovery artifacts are root-only under `/var/backups/n8n-migration-20261030`
on both hosts. The NUC's `final/cold-state.tar.gz` is the complete stopped-source
copy (950783130 bytes, SHA-256
`59f3b39dd50644bfa2575f795424645ea30a143560b7d653a31b0a1d4653f801`).
Its original `/home/nuc/config/n8n`, Docker volume `n8n_tmp_data`, and stopped
container remain in place. `final/workflows.json` records the exact ID manifest.
The original Caddy file is retained as `Caddyfile.before`.

The first regular target backup is
`/var/backups/n8n/20261030T174335Z.tar.gz`; the NUC fetched identical bytes to
`/home/nuc/config/n8n-dashserv-backup/20261030T174426Z.tar.gz` (3801718 bytes,
SHA-256 `fdba7edc770e116541c5b626bbd9b249002838eacc8556df799fea272d0d6d35`).
A separate extraction passed SQLite integrity/foreign-key checks and matched
all workflow IDs/flags; configuration, node_modules, tmp data, CA and runtime
metadata were present. Both backup/fetch services exited successfully and their
daily timers are enabled (04:15/05:15 UTC plus jitter). The live Borg source
includes `/home/nuc/config`, its timer is enabled and its last run succeeded;
the first Borg run containing these new artifacts is still pending.

For rollback after target writes: first quiesce and stop Dashserv, then take and
verify a new complete target backup. Restore that current state into a new NUC
directory, preserving the old source directories. Point the source role's
mounts at the restored current state and keep the exact original image. Enable
only NUC, validate and reload the n8n Caddy upstream back to the source, then
repeat the authenticated API and read-only shopping tests. Do not simply start
the old source container or restore its older OAuth/credential state. Retain
the latest target state and all recovery copies. NUC Caddy and home DNS remain
runtime dependencies; the NUC also remains the bridge to existing Borg backups.
