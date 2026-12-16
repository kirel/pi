# LiteLLM stable proxy upgrade

The official base digest is owned by `roles/llm_tools/defaults/main.yml`.
`Dockerfile.upgrade.j2` retains each deployed MCP runtime without copying the old
LiteLLM application. The new upstream OAuth self-service rules replace the old
Remote backport; the existing allow/deny regression checks pass unchanged.
Existing root identity and MCP paths are preserved, not broadened.

Use the existing playbook, one host group at a time:

```sh
uv run ansible-playbook setup.yml --tags litellm-upgrade-stage --limit litellm_local
uv run ansible-playbook setup.yml --tags litellm-upgrade-apply --limit litellm_local
# Verify the independent unit and run the inference/native MCP checks.
uv run ansible-playbook setup.yml --tags litellm-upgrade-accept --limit litellm_local
# Only after acceptance, repeat with --limit dashserv.
# On a rejected pending transaction:
uv run ansible-playbook setup.yml --tags litellm-upgrade-rollback --limit dashserv
```

The apply task starts a host-local systemd unit and returns before completion.
An Ansible success alone is not deployment success. The private transaction state
is `/var/lib/litellm-image-upgrade/transaction.json`; its selected scalar status
fields and the unit's JSON result may be inspected, never dump the whole state.
A separate 15-minute timer restores the previous image unless explicitly accepted.
Keep the previous image and private backups; do not prune.

Before replacement, the transaction checks mounts, command and runtime environment
against the stored Compose snapshot. It preserves the reviewed differences in
PATH/MCP/uv variables. It archives Compose, configuration, container metadata and a
fresh PostgreSQL custom-format dump, verifying its signature and `pg_restore --list`.
The original volumes and unrelated containers remain in place. Configuration
hash and neighbour IDs/start times must still match at acceptance.

Rollback restores the old Compose/image and checks its old version and readiness.
The watchdog acts only on an unaccepted transaction; acceptance disarms it.
Later deliberate rollback requires selecting the retained image/Compose backup
through the owning deployment rather than re-running the disarmed watchdog.
It does not overwrite the live database with an earlier dump or silently discard
intervening writes. The database archive remains available for an explicit full
recovery if backward startup ever fails. The local schema comparison found two
obsolete accounting queue tables; both were empty, and apply refuses a nonempty
queue. Remote had no removed Prisma models or fields.

Verification helpers:

- `scripts/litellm_upgrade_inference_check.py`: run on AI Lab with `local` or
  `remote`; consumes the existing Pi key through `op-sa` in that process.
  Tests model discovery, UI/readiness and synthetic, nonpersistent streaming
  inference without fallback. Local includes both Chat Completions and Responses.
- `scripts/hermes_litellm_upgrade_smoke.py`: feed through stdin to Python inside
  the existing Hausfee container, working directory `/opt/hermes`, with
  `litellm_local` or `litellm`. Uses native Hermes config/secret scope, fresh
  initialize/discovery over all pages and a non-personal read. Does not restart
  Hermes, send a chat, or export credentials/results.

The first local replacement exposed the stored legacy entrypoint, which no longer
exists in the new official image. The old proxy was restored and its inference
retested successfully. The transaction now selects the target image's official
entrypoint, and staging also runs its CLI help in an isolated container.

UI verification means HTTP availability and API authentication, not an interactive
SSO login. The harmless MCP probes do not exercise every upstream OAuth grant.
No model route, access grant, CPA or inference service is changed. The separately
approved Remote stdio compatibility switch is documented below.

## Initial result and Remote blocker

Local passed 1.109.0 -> 1.113.5: 20 models, complete non-fallback `home` streams
on both APIs, 178 native Hausfee MCP tools and the Immich version read.

Remote 1.103.0 -> 1.113.5 passed UI/readiness, 40 models and complete non-fallback
Responses inference, but native Hausfee discovery fell from 57 to 21 tools.
`fetch-fetch` was absent. The upstream `proxy/mcp_server/stdio_gate.py` now requires
`LITELLM_ENABLE_MCP_STDIO=true`; the existing Remote environment does not opt in.
The requested scope expressly excludes opt-in features, so the transaction was
rejected and Remote rollback selected. No flag or access grant was added.
Future apply now rejects this known incompatibility before backup or disruption.
The owner subsequently approved that switch to retain the existing stdio servers.

Remote rollback was verified against the exact old image (1.103.0), unchanged
configuration and unchanged neighbour container IDs/start times. Readiness/UI,
40-model discovery and a complete Responses request passed again. Native Hausfee
initialize/list/read passed with 51 tools; the six DIYFPV tools are currently
absent alongside DIYFPV upstream errors. This separate upstream issue was not
changed. No database dump was restored over newer writes. Both watchdogs are
disarmed; both private archives and prior images are retained.

## Approved Remote stdio continuation

`group_vars/dashserv.yml` now owns approval for the existing stdio transports.
The transaction adds only `LITELLM_ENABLE_MCP_STDIO=true` to the candidate and
accepted Compose environment. Rollback retains the original environment. Before
replacement and acceptance, it checks that the configured stdio aliases remain
exactly `fetch`, `tavily`, `n8n`, `notion`, with no DB-registered stdio servers.
Command allowlists, MCP ACLs and other runtime environment values are preserved.

Fresh preflight inventory: four configured stdio servers, zero DB MCP server
rows. Hausfee sees fetch=1, tavily=5, notion=24 tools; n8n is outside this client's
catalog (workflow_admin/coding_agents scope). Thus the earlier 57-to-21 change
comprised 30 stdio tools plus six unavailable DIYFPV HTTP tools, not 36 stdio tools.

Create/edit/delete server handlers require proxy-admin in both deployed and target
implementations. Three non-expired keys attached to the admin account are restricted
to `llm_api_routes`; the target's native all-role route validator rejects MCP
configuration mutations for that restriction. Other account roles are viewers.
No account, key, team, grant or route restriction is modified.

The native smoke helper can snapshot tool names privately inside the client and
compare exact sets after upgrade; it outputs only catalog counts and differences,
never credentials or tool content. Inference uses the existing Pi credentials
separately, without requiring MCP access for those keys.

The first approved candidate restored fetch but exposed a packaging defect:
Docker COPY dereferenced the three npm bin symlinks, breaking package-relative
imports/assets. Native discovery returned 22 instead of 51 tools. The candidate
was rejected; rollback to 1.103.0 restored the exact 51-tool set and fetch read.
The upgrade Dockerfile now recreates the original Tavily, Notion and n8n symlink
targets within the unchanged copied npm packages. An isolated, network-disabled
initialize/tools-list test with synthetic credentials passed for all three:
Tavily 5, Notion 24, n8n 28 tools. This n8n count is package discovery, not proof
of workflow access through Hausfee, which remains outside that server's scope.

The corrected Remote candidate was accepted after a fresh verified PostgreSQL
archive and independent rollout. Runtime package metadata reports 1.113.5;
`LITELLM_ENABLE_MCP_STDIO=true` is present both in the running process and persisted
Compose. The running image matches the staged build, and the acknowledgement
watchdog is disarmed. Previous images, archives and rollback configuration remain
private and retained; the rejected candidate exercised successful rollback.

Final verification used the same native Hausfee connection and exact tool-name
snapshot: 51 tools, zero additions/removals, successful fetch read. Counts are
craft_family=4, fetch=1, google_maps=6, notion=24, shopping=4, tavily=5, todoist=7.
DIYFPV remains unavailable independently of this upgrade, as in the immediate
baseline. No private upstream contents were read. Pi Remote model discovery
returned 40 models; a synthetic nonpersistent Responses stream completed with
text and fallback disabled. UI/readiness returned 200; unauthenticated model
discovery returned 401. Interactive SSO and every upstream grant were not tested.

Metadata fingerprints for persistent key policy, object permissions, team policy
and account roles remained identical. The configuration hash and all neighbouring
container identities/start times remained unchanged. Local LiteLLM's container,
image, start time and configuration also matched its preflight snapshot; it
remained on 1.113.5 and was not deployed. Remote-only Ansible check/diff reported
changed=0 and failed=0. Repeating the actual Remote apply tag after acceptance also
reported changed=0 and failed=0, without another proxy replacement.
