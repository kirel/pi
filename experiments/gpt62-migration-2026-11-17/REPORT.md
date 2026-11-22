# GPT-6.2 migration — 2026-11-17

Status: implemented and verified within the authorized scope. No commit/push.

Controller pre-existing file snapshots: `/tmp/gpt62-controller-before-hvppn9yl` (private).

T3 project before: `pi`, default `codex/gpt-6-astra`.

## Changes and execution

Only six existing owning files were changed by this task; `task-only.diff` compares them against the already-dirty starting checkout, not Git HEAD:

- `roles/cpa/defaults/main.yml`: `eceasy/cli-proxy-api:v8.0.64` → `v8.0.77`.
- `group_vars/dashserv.yml`: CPA catalog URL moved from commit `effbac168acf1bc14ebdbd1c97de8264ac449f0f` to the verified `v8.0.77` catalog. The old explicit pin otherwise suppresses the new binary's 6.2 catalog.
- `group_vars/all/llms.yml`: two additive aliases, `gpt-6.2-sol-cpa` → `openai/gpt-6.2-sol` and `gpt-6.2-astra-cpa` → `openai/gpt-6.2-astra`, both through `http://cpa:8317/v1`. Existing aliases retained.
- `group_vars/all/access.yml`: the two aliases added to existing `all_models` and `docker_chat` profiles; inherited Local/Pi model grants follow the existing projections. No new capability or wildcard.
- `group_vars/all/hermes_mcp.yml`: shared cloud main and delegation defaults → `gpt-6.2-sol-cpa`.
- `group_vars/hetzner.yml`: Sabine's first MoA reference and aggregator → `gpt-6.2-astra-cpa`.

Runtime operations used the existing `roles/litellm_remote/files/update-image-models.py`, with private stdin, directly on Dashserv. The image was pulled first. First invocation: image `v8.0.77`, `models: []` (CPA-only recreation). Corrected route invocation: the two central model definitions, `template_model: gpt-6.1-sol-cpa`, and the owning catalog URL. Only the existing remote LiteLLM proxy was recreated for its configuration change; no proxy image upgrade. PostgreSQL, Redis and Caddy remained untouched.

Authorization commands:

```text
uv run ansible-playbook access-policy.yml --check --limit litellm_local,dashserv
uv run ansible-playbook access-policy.yml --limit litellm_local,dashserv
uv run ansible-playbook access-policy.yml --check --limit litellm_local,dashserv
```

The plan and application contained only `models` field changes, no deletion, key rotation, team reassignment or MCP changes. Remote: eight keys and five teams; local: seven keys and five teams. Remote before/after inspection confirmed exactly the two new aliases added and zero old grants removed. A repeated native apply of CPA/routes returned `changed: false`; the repeated ACL check reported `changed=0` on both gateways.

## Hermes and sessions

Bare-metal settings used `/home/daniel/.local/bin/hermes config set`; Docker settings used `/opt/hermes/bin/hermes config set`. Both `model.default` and `delegation.model` now read `gpt-6.2-sol-cpa` in bare metal, Anna, Marian, Nele, Multipurpose and Sabine. Sabine's native MoA reference and aggregator also read back as 6.2 Astra. Semantic comparisons found no other configuration changes. Native repeat checks found no fields to change, including checks as the actual Docker `hermes` user after restoring role-owned file metadata (`10000:10000`, `0600`).

Three enabled bare-metal jobs were updated through `hermes cron edit ID --model gpt-6.2-sol-cpa`:

| Job | ID | Result |
| --- | --- | --- |
| morning-synthesis | `3c162cefc3f7` | model read back; schedule and next execution unchanged |
| evening-briefing | `22a8cf9975b2` | model read back; schedule and next execution unchanged |
| weekly-review | `4f19bb349848` | model read back; schedule and next execution unchanged |

The three collector scripts retain `gpt-6-luna-cpa`. No live cron JSON was hand-edited.

Nine saved routing overrides were migrated through the running gateway's native `session.mutate` model operation with revision/generation fences: seven bare-metal, one Marian, one Multipurpose. Native confirmation receipts were honored using their returned confirmation tokens. Two legacy bare-metal `custom:KireLabs LiteLLM` labels were mapped to `custom:kirelabs-litellm` only after exact endpoint equality against the current provider configuration. No source patches, direct database writes, transcript rewrites, session resets or gateway restarts were used.

Readback: zero old GPT-6 Astra/Sol or GPT-6.1 Sol pins in active settings and saved routing overrides for the six cloud agents. Other overrides (GLM and GPT-5.6 Sol/Terra) remain. Every session ID in each pre-migration database backup still exists, and message counts did not decrease: baseline session counts were bare metal 7,664; Anna 81; Marian 274; Nele 27; Multipurpose 128; Sabine 17. Historical model labels in messages/session rows were deliberately retained.

## Runtime and inference proof

- Actual CPA binary: `v8.0.77`, commit `a5e8f69`, built `2026-11-17T22:19:15Z`.
- Account auth-file count remains five. Existing auth/config/usage mounts retained; no manual auth refresh or rotation. Old `v8.0.64` image remains installed.
- CPA catalog includes old GPT-6 Astra/Sol, GPT-6.1 Sol/Terra, Luna and both 6.2 IDs. Argon and Gemini 3.8 Flash remain; Carbon is still absent, consistent with its pre-existing upstream blocker.
- Remote LiteLLM: all 44 old route definitions are semantically unchanged; exactly two new routes added.

| Test | Sol | Astra |
| --- | --- | --- |
| Direct CPA Responses | HTTP 200, returned `gpt-6.2-sol` | HTTP 200, returned `gpt-6.2-astra` |
| Actual restricted Anna key → LiteLLM `/v1/responses`, minimal inference | completed, `OK`, returned `gpt-6.2-sol-cpa` | completed, `OK`, returned `gpt-6.2-astra-cpa` |
| Same LiteLLM Responses path, function roundtrip | valid `migration_probe({value:17})`, submitted tool result, exact final marker | same |

Gateway tests set `disable_fallbacks: true`, `fallbacks: []`, `num_retries: 0`, reasoning `low`. Route metadata was checked against each exact upstream ID before requests. Tool tests used full Responses input/output replay, including `function_call_output`, not a model self-report. Eight successful inference requests in total (six gateway requests, two direct CPA requests). Response identifiers and raw responses were not retained in this report.

Actual key-filtered `/model/info` returned both routes for all five family credentials and the existing bare-metal credential. Native authorization reconciliation/readback verified the corresponding team ceilings. The existing Mealie credential rejected old Astra, 6.2 Astra and 6.2 Sol with HTTP 403 each; it was not granted additional models. Sanitized Ansible evidence is in `credential-checks.txt`.

All five family API health endpoints returned HTTP 200. Bare-metal systemd remained active with the original `MainPID=616193`. Local Hermes health returned 200; it remains `home-hermes`, empty delegation and empty fallbacks. Its container start time remains `2026-11-16T13:53:01.333440779Z`; local LiteLLM remains started `2026-11-08T23:09:01.25890869Z` and has zero 6.2 CPA routes. No local inference/GPU, HyperQwen, ChatBridge, voice or image settings were changed.

Remote readiness and CPA HTTPS returned 200. Remote starts at final verification: CPA `2026-11-17T22:33:44.510561944Z`, proxy `2026-11-17T22:39:31.952755153Z`; PostgreSQL/Redis retain their October 21 starts and Caddy its November 11 start.

## T3 / Pi

Supported T3 APIs changed project `pi` (`4a07124b-8799-4a11-872d-1c33cb34af68`) default from `codex/gpt-6-astra` to `codex/gpt-6.2-astra`, and this thread's configured model from `gpt-6.1-sol` to `gpt-6.2-sol`. Both settings were read back. The current turn was not interrupted; the thread selection governs its next turn. T3 version stays `0.1.7-nightly.20261031.3991`, Codex CLI stays `0.166.0`; its existing cache already contains both 6.2 models. No speculative core upgrade or direct T3 database edit.

Standalone Pi defaults observed here and on AI Lab are GPT-5.6 Sol, Hetzner and NUC root GPT-5.5; these are outside the requested GPT-6/6.1 replacement and were retained. Dashserv has no default in the checked user settings. A nameserver SSH read was unavailable (exit 255); no changes were attempted there. An unrelated existing `agentgateway`/ChatBridge GPT-6.1 route and its narrow key were intentionally left with the explicitly protected ChatBridge work. Unassigned/legacy keys were not brought into the central policy or widened.

Thread: <t3-thread://v2/7775877f-010b-4fe5-879f-1599f925bb9f/mcp:launch:6f7e87b0a195c27d3f2062f9f3de996bdba6b741deb23c1e84fff5afc7a7bf36>

## Backups and rollback

Private runtime backups (contain sensitive data; paths only):

- CPA image/config envelope before update: `/opt/litellm-remote/image-models-backup-6ot786my`.
- Before corrected catalog/routes: `/opt/litellm-remote/image-models-backup-3odnc6ok`.
- ACL fields: remote `/opt/litellm-remote/access-before-i0l6glyj.json`; local `/home/daniel/config/litellm/access-before-f6z7v98k.json`.
- Bare metal config, cron, routing index and consistent SQLite backup: `/home/daniel/.hermes/gpt62-before-0jrnckf_`.
- Docker config, routing index and consistent SQLite backups: `/opt/hermes-agents/anna/data/gpt62-before-lslm8nj9`, `/opt/hermes-agents/marian/data/gpt62-before-gjbxy8q6`, `/opt/hermes-agents/nele/data/gpt62-before-sj5kpeq9`, `/opt/hermes-agents/multipurpose/data/gpt62-before-64b7xfg2`, `/opt/hermes-agents/sabine/data/gpt62-before-_ol0y8i8`.

Rollback consumers first through native `config set` / `cron edit` / fenced `session.mutate`, taking prior selections from these private backups. Do not restore old whole databases or erase concurrent messages. T3 project/thread selections can be reversed through the same native settings APIs. If CPA must roll back, use the same existing image helper with image `eceasy/cli-proxy-api:v8.0.64`, `models: []` and the old catalog URL; preserve new routes until all consumers have reverted. The access reconciler supports `--restore <private access-before file> --apply` with the appropriate `--site` and config root; review concurrent grants before restoring. Controller changes can be reversed using `task-only.diff`, preserving all pre-existing work.

## Checks, recovered errors and limits

Passed: owning Ansible playbook syntax checks, `git diff --check`, native CPA/routes repeat apply (`changed: false`), ACL repeat check (`changed=0` both sites), native Hermes/cron repeat checks, config semantic comparisons, all session/message preservation checks and the inference/authorization checks above.

Existing issue: Docker Hermes CLI warned of an out-of-sync pnpm artifact before any changes; no rebuild was attempted. Existing Carbon account/model availability remains blocked.

Recovered during this task: the first routes-only attempt encountered the old external catalog pin and rolled back (`AssertionError`, private backup `/opt/litellm-remote/image-models-backup-rp2pplo8`). Its helper also recreated the old proxy during rollback; readiness recovered. The owning pin was corrected and the transaction then passed. Test harness environment/import/key lookup failures were corrected without exposing values. Docker native config commands initially ran as root and recreated root-owned files; ownership was corrected to role-managed `10000:10000`, `0600`, then config readability and idempotence were verified as `hermes`. Initial root session clients were refused; retries used the native authorized `hermes` user. Old provider-label and native confirmation refusals were handled as described above, without bypassing guards.

Not tested: a future scheduled execution of the three jobs, actual family chat delivery, delegation execution inside Hermes, or a new T3 turn on the newly configured model. Their settings/readbacks and the actual shared model/tool transport were tested. No unrelated service rollout, git pull, commit or push.

Upstream evidence: <https://github.com/router-for-me/CLIProxyAPI/releases/tag/v8.0.77>, <https://developers.openai.com/api/docs/models/gpt-6.2-sol>, <https://developers.openai.com/api/docs/models/gpt-6.2-astra>.
