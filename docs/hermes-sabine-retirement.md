# Standalone Sabine Hermes retirement — 2026-12-09

Owner requested retirement because Sabine uses Hausfee. This does not retire her
account, credentials, household access, or any shared skill/data source.

## Declarative owner and apply

`group_vars/hetzner.yml` sets `hermes_docker_retired_agents: [sabine]`.
The Docker role retains service definitions and state, uses the inactive `retired`
Compose profile with restart policy `no`, skips stopped runtimes in Docker exec
configuration/OAuth tasks, and excludes them from watchdog recovery and normal
explicit tool-rollout service lists.

Run `uv run ansible-playbook hermes-retire.yml --check`, then without `--check`.
The narrow playbook changes only Sabine's existing live Compose entries and the
single watchdog agent entry. It does not render pending unrelated fleet changes,
reload shared Caddy, delete services, remove volumes, or revoke credentials.

## Verified live result

- Exact target: `hermes-sabine`, plus its dedicated `caddy-hermes-sabine` and
  `ts-hermes-sabine`. All three stopped, restart policy `no`.
- Native gateway `session.active_list` empty immediately before stopping.
  No cron definitions or enabled jobs were present; nothing was transplanted.
- Compose default-start dry run succeeds and contains no Sabine services.
  The watchdog agent list excludes Sabine; the shared timer remains intact.
- Hausfee, Anna, Marian and Nele remain running. Their container IDs, start times
  and environment/access configuration are unchanged. No test messages were sent;
  configured access preservation is not an end-to-end Telegram conversation test.
- Source data under `/opt/hermes-agents/sabine` remains in place (about 266 MiB).
  The complete agent directory, including data, configuration, memory, sessions,
  Caddy/Tailscale state and local mounts, is archived in
  `/opt/hermes-agents/retired-sabine-7mnaygix/state.tar.gz`.
  Backup directory mode 0700, archive and config/policy snapshots 0600, root-owned.
  Archived `data/config.yaml` and `data/state.db` were verified byte-for-byte.
  Shared mounts and skill repositories remain untouched and are not duplicated.
- Dedicated ingress stops with its Caddy/Tailscale sidecars. DNS, Tailnet identity,
  bot registration, monitoring labels and credentials are retained for rollback;
  no shared ingress reload was performed. Retained monitoring may show it offline.

## Rollback

No data restore is needed for normal reactivation. Remove Sabine from
`hermes_docker_retired_agents`, validate, and apply only the Sabine service entries
and watchdog membership. Restore the original restart policies from the private
`policies.json` snapshot. Start the existing Tailscale sidecar first, then Hermes
and its Caddy sidecar; verify native gateway health and the intended caller.
Do not replace the entire live Compose file with the old snapshot, because later
unrelated changes may exist. The saved Compose/watchdog files are recovery evidence
for a targeted diff, not permission for broad rollback.

If source data is damaged, first preserve the current directory and restore only
Sabine's archived subtree while her containers are stopped. Never restore shared
skills or household data from this retirement operation. Do not delete the archive,
retained containers, credentials, or Tailnet registration without separate approval.
