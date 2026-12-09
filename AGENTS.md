# AGENTS.md

Guidance for AI agents working in this **Ansible-based homelab infrastructure**.

## Find the owning configuration first

Read [setup.yml](setup.yml) for role placement/tags and [inventory](inventory)
for hosts and SSH users. Inspect the working-tree diff before editing; preserve
unrelated work. Role defaults may be overridden by `group_vars/all/`, group
variables and host variables. Check those overrides before changing a default.

| Change | Start here | Execution / guide |
| --- | --- | --- |
| Service URL, backend, proxy access | [service catalog](group_vars/all/services.yml), `roles/caddy/` | Caddy + Pi-hole; deployment rules below |
| Homepage entry | [static links](group_vars/all/homepage.yml), service `homepage` metadata, owning role labels | `homepage-config`; [guide](docs/autokuma.md) |
| Public DNS record | [DNS records](group_vars/all/regfish_dns.yml), service `dns` metadata | [Regfish guide](roles/regfish_dns/README.md) |
| LAN/Tailnet DNS | [resolver configuration](group_vars/all/internal_dns.yml), `roles/pihole/`, `roles/split_dns/`, `roles/tailscale_dns/` | `internal-dns.yml`, `tailscale-dns.yml`; [failover](docs/dns-failover-2026-10-22.md) |
| Router IPv6 / tunnel MTU | `roles/router_ipv6/`, `roles/tailscale_router/`, group overrides | `router-ipv6.yml`; [MTU findings](docs/hermes-tailnet-mtu-2026-10-27.md), [throttled uplink](docs/uplink-throttled-2026-10-31.md) |
| Models, aliases, context, serving commands | [LLM configuration](group_vars/all/llms.yml) | `llm-inference` for serving changes; `llm-tools` for gateway mappings |
| Inference images / GPU runtime | [inference defaults](roles/llm_inference/defaults/main.yml), `roles/llm_inference/`, `roles/gpu/` | `llm-inference`; preserve GPU boundaries below |
| Local model benchmarks | [benchmark standard](docs/local-model-benchmarks.md), `scripts/benchmark_*.py`, `experiments/` | Compare against live `home-hermes` / `home-ha` baseline in `group_vars/all/llms.yml` |
| MCP catalog / packages | [LLM tools defaults](roles/llm_tools/defaults/main.yml), `litellm_mcp_servers` | `llm-tools`; MCP rules below |
| Client models, MCP grants, Hermes routing | [shared LiteLLM keys](group_vars/all/hermes_litellm_keys.yml), [Hermes routing](group_vars/all/hermes_routing.yml), [cloud fleet](group_vars/hetzner.yml), [local fleet](group_vars/ailab_ubuntus.yml) | `llm-tools` for keys/teams; owning Hermes role for runtime settings |
| Remote LiteLLM | `roles/litellm_remote/`, `scripts/litellm_remote_snapshot.py` | [snapshot guide](docs/litellm-remote-2026-10-21.md); separate from local deployments |
| Login / OIDC / auth proxy | [clients](group_vars/all/pocket_id.yml), service `auth` metadata, `roles/pocket_id/`, `roles/pocket_id_proxy/` | [Pocket ID](docs/pocket-id.md), [LiteLLM SSO](docs/litellm-pocket-id.md) |
| Monitoring / alerts | `roles/monitoring/`, `roles/cloud_monitoring/`, [alert configuration](group_vars/all/monitoring_hermes.yml), `roles/hermes_monitoring/` | [monitoring](docs/autokuma.md), [alerts](docs/hermes-kuma-alerts.md) |
| Bare-metal / Docker Hermes | `roles/hermes_baremetal/` / `roles/hermes_docker/` | [bare metal](roles/hermes_baremetal/README.md), [Docker](roles/hermes_docker/README.md); management boundary below |
| T3 Code | `roles/t3_code/` | [runtime guide](roles/t3_code/README.md), [MCP guide](docs/t3-mcp-litellm.md) |
| Storage / backup | `roles/zfs/`, `roles/storage/`, `roles/borgmatic/`, `roles/borgmatic_offsite/`, `roles/backupnas/` | [ZFS](roles/zfs/README.md), [offsite](docs/backup-offsite.md), [NAS](docs/backupnas.md) |
| Application configuration | Owning `roles/<service>/tasks/`, `defaults/`, `templates/`; matching group overrides | Find role tag and host in `setup.yml` |

Keep model lists, versions, addresses and tuning values in their owning
configuration. Documentation should explain ownership, constraints and verification,
not maintain a second copy. Dated reports in `docs/` and `experiments/` are evidence
for their recorded setup, not current defaults.

## Core Concepts

- **Services:** `group_vars/all/services.yml` is the source of truth for proxied services (`target`, `http_port`, `domain`, `group`).
- **Homepage:** Docker labels provide discovered entries; `services.<name>.homepage.source: static` provides static entries for catalog services. Direct external/Tailnet links belong in `homepage_static_services` in `group_vars/all/homepage.yml`. Both are Ansible-managed. Do not add a proxy service just to create a dashboard link.
- **MCP:** `litellm_mcp_servers` in `roles/llm_tools/defaults/main.yml` is the source of truth. LiteLLM config, Dockerfile npm/uv preinstalls, and stdio allowlist are rendered from it.
- **DNS/SSL:** Pi-hole creates host A-records and service CNAMEs; Caddy terminates `*.kirelabs.org` TLS via Regfish DNS-01.
- **Regfish DNS:** `group_vars/all/regfish_dns.yml` owns standalone records; optional `services.<name>.dns` owns the record for that service's `domain`. DNS publication and Caddy's `public` access policy are independent. See `roles/regfish_dns/README.md`.

## Secret Handover through 1Password

User-facing credentials are handed over only via a 1Password item in the homelab vault, never as a file path on a host.

- The 1Password vault `homelab` is the preferred secure handover channel when Daniel needs to provide an agent with a password, token, key, or other secret. Ask for or accept an `op://homelab/...` reference instead of asking Daniel to paste the resolved value into chat.
- `ailab-ubuntu` has the 1Password CLI at `/usr/bin/op` and the authenticated service-account wrapper `/usr/local/bin/op-sa`. Verify availability before use; when the active execution environment lacks `op`, run the complete secret-consuming operation remotely on `ailab-ubuntu` rather than returning the secret over SSH.
- Resolve and consume a secret within the same shell or process. Never run `op-sa read` in a way that emits the resolved value into tool output, logs, command arguments, diffs, facts, debug tasks, or the conversation context. Pass it directly through stdin, a narrowly scoped environment variable, or a temporary `0600` file that is removed immediately after use, according to what the target tool safely supports.
- Secret references, item names, and field names may be handled declaratively; resolved secret values must not be inspected, repeated, summarized, compared, or copied into repository files. Use `no_log: true` and `diff: false` for Ansible tasks that may expose them.
- Retrieve only the explicitly requested field and preserve the scope of the existing service account. If a target command cannot accept the secret without exposing it, stop and ask for a safer integration path.
- The `op-sa` service account requires network access. It is a handover and runtime-secret mechanism, not the offline recovery path for Ansible Vault; controller-local Vault password files remain separate.

## Deployments

Commit and push homelab changes directly to the default branch; do not create pull requests.

```bash
# Full deploy
uv run ansible-playbook setup.yml

# Regfish DNS: inspect the live plan, then apply
uv run ansible-playbook regfish-dns.yml --check
uv run ansible-playbook regfish-dns.yml

# Services/DNS/proxy after group_vars/all/services.yml changes
uv run ansible-playbook setup.yml --tags caddy --limit homelab
uv run ansible-playbook setup.yml --tags pihole --limit nameserver,homelab

# LiteLLM / MCP config and image changes
uv run ansible-playbook setup.yml --tags llm-tools --limit litellm_local

# LLM inference changes
uv run ansible-playbook setup.yml --tags llm-inference --limit ailab_ubuntus

# Homepage configuration only (no image pull)
uv run ansible-playbook setup.yml --tags homepage-config --limit homelab

# Independent Cloud Kuma on Dashserv
uv run ansible-playbook setup.yml --tags cloud-monitoring --limit dashserv
```

**Rules:**
- After editing `services.yml`, redeploy **Caddy + Pi-hole**.
- After changing a service `dns` block or `regfish_dns.yml`, also run the Regfish playbook. Never purge undeclared records; deletion requires `state: absent`. Keep ACME records with Caddy and automatic/inactive records `state: observed`.
- After editing `litellm_mcp_servers`, deploy **llm-tools only** unless a service entry also changed.
- After changing static Homepage entries, deploy **homepage-config**. A Homepage-only link does not require Caddy or Pi-hole deployment.

## Monitoring and Homepage

- Local Kuma (`https://uptime.kirelabs.org`) is managed by `roles/monitoring`; independent Cloud Kuma (`http://100.121.44.75:3001`) by `roles/cloud_monitoring` on Dashserv. `monitoring-stability.yml` deploys both roles; `setup.yml` also includes the cloud role with tag `cloud-monitoring`.
- Cloud Kuma binds to its Tailnet address only, with persistent state under `/opt/cloud-monitoring`. Keep its direct access independent of home Caddy/DNS. Homepage links to it under **Monitoring → Uptime Kuma Cloud**; the browser needs a route to that Tailnet address. Homepage itself still runs at home.
- Cloud monitor definitions, image and listener defaults live in `roles/cloud_monitoring/defaults/main.yml`. The cloud instance checks remote LiteLLM readiness, the Hetzner Hermes TCP listener, and one home-uplink/HA endpoint. It does not duplicate all local monitors.
- Cloud deployment reads the existing Telegram notification privately from local Kuma, so configuration updates require the NUC. Runtime Telegram delivery is independent of the NUC. Never print cloud bootstrap credentials or rendered notification files.
- Verify fresh monitor heartbeats, not just container health or green status. For Homepage changes, verify `/api/services` contains the entry and the target URL responds; this alone does not prove authenticated Kuma functionality. See [AutoKuma documentation](docs/autokuma.md) for maintenance, deployment and known limitations.

## Central access policy

`group_vars/all/access.yml` owns client groups, capability assignments and model
permissions. Its separate `login` section owns Pocket ID identities and web-login
groups. Login membership and client owner metadata never grant bot permissions.
`household_agents` lists the three household Hermes clients; `login.groups.family`
is a separate identity-provider group. Read the policy before granting access. Existing role
variables are projections of this policy. MCP implementations remain in the
catalog, model routes in `llms.yml`, and secrets in their existing secure stores.
Use `access-policy.yml --check` for a live permission plan and `access-policy.yml`
for the targeted API reconciliation. Unknown legacy clients are reported and
preserved until their ownership is confirmed. See [access policy](docs/access-policy.md).

For future MCP integrations, assign servers to capabilities in the central policy;
existing recipients of a capability receive its new servers. Include Daniel's
bare-metal Hermes by default when introducing a new capability, without granting
it redundant `home_control`. Additional Docker Hermes clients require an explicit
group assignment. Keep the local-model Hermes toolset small. Model upgrades are
manual; successors normally replace the previous default/grant rather than expand
the curated selection. See the agreed rules in `docs/access-policy.md`.

## MCP Setup

Add agent/LiteLLM MCP servers only in `litellm_mcp_servers`:

```yaml
my_server:
  transport: stdio
  command: my-mcp-binary        # direct installed binary; avoid npx/uvx at runtime
  env:
    API_KEY: "{{ my_secret }}"
  access_groups: ["code"]      # choose the appropriate existing capability group
  install:                      # optional preinstall in LiteLLM image
    manager: npm                # or: uv
    package: my-mcp-package     # npm
    # args: ["my-mcp-package"] # uv tool install args
```

- **stdio:** use direct binaries. `install.manager: npm|uv` preinstalls them in the LiteLLM image; non-default commands are auto-added to `LITELLM_MCP_STDIO_EXTRA_COMMANDS`.
- **remote HTTP/SSE:** use `url` plus auth fields (`auth_type`, `auth_value`, `static_headers`, etc.).
- **Do not** add standalone containers or `services.yml` entries for MCP servers only used by LiteLLM. Exception: direct network clients need an HTTP endpoint (example: `google-workspace-mcp`).
- Verify via `https://litellm.kirelabs.org/mcp/` with a valid LiteLLM bearer token and `Accept: application/json, text/event-stream`, or inspect `docker logs litellm-proxy-container` for MCP allowlist/discovery errors.

### MCP Permission Model

- **Server membership:** `group_vars/all/access.yml` defines capability membership; `litellm_mcp_servers.<server>.access_groups` derives it for the gateway catalog. Change the central policy, not an independent group list.
- **Client grants:** Virtual keys and teams receive `mcp_access_groups` through their LiteLLM `object_permission`. Shared managed keys/teams live in `group_vars/all/hermes_litellm_keys.yml`; Docker Hermes key grants live in `group_vars/hetzner.yml` and `group_vars/ailab_ubuntus.yml`. Match the actual key and its team when checking access; a team restriction can narrow a key's grants.
- **Broad availability remains group-based:** When a server should be available to everyone, use the existing groups. DIYFPV belongs to all current capability groups. Do not substitute `allow_all_keys: true`, remove group restrictions, or widen unrelated client grants. When adding a new group, review membership of shared servers as well.
- **Model and tool permissions are separate:** Model lists and model access groups do not grant MCP access. `mcp_tool_permissions` further limits individual tools by server ID; preserve existing allowlists such as Todoist's shopping tools. URL/header server selection narrows discovery and does not grant permissions.
- **Shared credentials and user OAuth are distinct:** A server-side bearer token is shared by authorized clients; resolve handover secrets securely and store them encrypted in Ansible Vault. OAuth servers can additionally require each user's authorization. Group membership alone is not proof that downstream authentication works.
- **Verification:** After deploying server membership changes with `--tags llm-tools --limit litellm_local`, test actual MCP discovery and a read-only call using a restricted key with a matching group. Also check denial for a key with explicit unrelated permissions. An admin/master-key test alone does not validate group access.

## Hermes Agents

### Bare-Metal Main Hermes

- **Identity:** Daniel's main Hermes agent is a manually installed bare-metal instance on the Hetzner host `ubuntu-8gb-fsn1-1` (`100.82.91.51`), running as user `daniel`. Its state and primary configuration live under `/home/daniel/.hermes`; do not confuse it with any `hermes-*` Docker container.
- **Management boundary:** The `hermes_baremetal` role manages the runtime envelope: initial bootstrap, read-only update checks, the environment block in `/home/daniel/.hermes/.env`, user systemd services, dashboard metadata, and the host-Caddy publishing integration. Real Hermes updates remain explicit and use `hermes update --backup`. The main `config.yaml`, direct MCP entries, personal provider setup, and 1Password-backed secrets remain manual. Do not replace or broadly template `config.yaml`, remove manual MCP entries, or redeploy the Docker Hermes role when changing this agent.
- **Chat providers:** Keep model traffic through LiteLLM. Read model, reasoning and fallback defaults in `group_vars/all/hermes_routing.yml` and fleet overrides in `group_vars/hetzner.yml` / `group_vars/ailab_ubuntus.yml`. Do not restore direct provider keys or OAuth logins in Hermes.
- **LiteLLM use:** LiteLLM provides chat, image generation, `home-asr`, `home-tts`, and the central MCP gateway. The existing LiteLLM key alias is `hermes`; its encrypted value and declarative permissions are managed through `litellm_managed_virtual_keys` in `group_vars/all/hermes_litellm_keys.yml`.
- **MCP access:** This is the trusted full-capability agent; its grants are defined in `group_vars/all/hermes_litellm_keys.yml`. `home_admin` already includes Home Assistant control, so do not also grant `home_control`.
- **Todoist:** Even this full-capability agent uses the seven-tool shopping allowlist from `hermes_mcp_tool_profiles.shopping.todoist`; broad system access does not require loading the other Todoist project-management tools.
- **Media MCP:** `media_generation` grants WanGP to Daniel, Anna, Marian, and Nele. MCP v2 uploads/downloads use native Gallery HTTP transfers against `https://wan2gp.kirelabs.org`, independently of LiteLLM MCP. `comfyui` grants ComfyUI only to Daniel. His dedicated WanGP SSH key remains personal and is used for management/archiving, not required for shared generation. Preserve both key and team restrictions.
- **Direct MCP:** Craft is configured directly in the manual Hermes config and does not pass through LiteLLM. Preserve it when inspecting or changing the agent.
- **Skills and secrets:** The agent loads personal skills from `~/.agents/skills` and resolves runtime secrets through its existing 1Password integration. Never print or copy values from `/home/daniel/.hermes/.env`, `config.yaml`, process environments, or LiteLLM-rendered configs.
- **Service publishing:** The shared Ansible-owned `caddy-proxy` skill uses `hermes-service` for both runtimes. Bare metal publishes below `*.hermes.kirelabs.org` through the Hetzner host Caddy; Docker agents publish below their existing `*.{agent}.kirelabs.org` Caddy sidecars. The Regfish token belongs only to Caddy and must never be exposed to Hermes.
- **Deployment:** Changes to its LiteLLM MCP catalog or managed virtual-key permissions use `uv run ansible-playbook setup.yml --tags llm-tools --limit litellm_local`. Runtime-envelope changes use `uv run ansible-playbook setup.yml --tags hermes-baremetal --limit ubuntu-8gb-fsn1-1` and require live verification on `100.82.91.51`. Real Hermes updates remain a separate interactive operation.

## LLM Notes

- **LiteLLM:** `https://litellm.kirelabs.org`; if `/health/readiness` says `Not connected to the query engine`, run `docker restart litellm-proxy-container` to trigger Prisma migrations.
- **LlamaSwap:** `http://ailab-ubuntu.lan:9292`; useful endpoints: `/logs`, `/logs/stream`, `/running`.
- **GPUs:** GPU0+GPU1 (RTX 3090) run LLM inference plus embedding/STT/TTS. GPU2 (RTX 5060 Ti eGPU) is reserved for Wolf/ComfyUI/Wan2GP and gaming; do not use it for LLM inference or LLM benchmarks.
- **Serving configuration:** Read `group_vars/all/llms.yml` for model selection, aliases, backend commands and resource limits; `roles/llm_inference/defaults/main.yml` owns runtime image pins. Do not copy these values into this guide.
- **Resource changes:** Preserve room for resident embedding/STT/TTS alongside inference. Do not rely on llama.cpp `--fit` with tensor parallelism. Validate changes against the actual backend and simultaneous workload; historical benchmark recommendations apply only to the measured setup.
- **Prompt cache:** Inspect the backend's existing request variants before introducing another serving process. A separate process can discard reusable GPU/host caches; keep message/tool serialization stable.

### Local Model Benchmarks

Always resolve the active baseline dynamically from `group_vars/all/llms.yml`
(`model_group_alias.home-hermes` and `home-ha` / `home`), never from older
reports. Do not invent an ad-hoc suite or report format when existing fixtures
cover the test; follow the standard protocol and report template in
[docs/local-model-benchmarks.md](docs/local-model-benchmarks.md).

- **Reuse historical baselines by default:** Look up existing results in
  `experiments/local-model-benchmarks.json` with `scripts/benchmark_results.py`.
  Resolving the current baseline does not mean rerunning it. Rerun only on an
  explicit request or a documented material change affecting comparability.
  Store protocol versions, fixture/harness hashes, runtime parameters, seeds,
  raw rows and exclusions so later candidates can reuse the same references.

- **Scope tiers (pick the smallest tier that answers the request):**
  1. **Screening (default for a new candidate):** fit & VRAM reserve alongside
     resident embedding/ASR/TTS on GPU0+GPU1 (never GPU2), cold/warm serving
     probes (4K/16K/64K + sustained decode), and a short real-path smoke
     through local LiteLLM (Responses/Chat bridge, tool call, thinking/nothink
     separation, vision if supported).
  2. **Decision benchmark (before switching `home-hermes` / `home-ha`):**
     Screening plus the simulated Home Assistant Assist suite
     (`scripts/benchmark_ha_assist.py`, preliminary `ha-assist/v0.1`: production
     prompt, captured tool schemas, synthetic home; tracking pass rate and
     unrequested actions separately). The legacy 52-case suite is only for
     historical comparison; the Hermes `AIAgent` suite has been removed.
  3. **Production qualification:** Decision benchmark plus active concurrent
     embedding/ASR/TTS stress, filled-context needle verification near the
     target context window, and rollback verification.
- **Measurement controls:** Run an unscored warmup, verify LlamaSwap/GPU idle
  state first (abort/exclude rows on concurrent traffic in the `3090` swap
  group), isolate cold prefill with unique prefixes (reject >32 cached tokens),
  separate thinking TTFT from first visible token, report engine timings
  alongside client SSE rates (required for speculative decoding), sample GPU
  VRAM minimum and temperature/throttling, and match or explicitly document
  sampling/reasoning differences.
- **Documentation & artifacts:** Store every benchmark under
  `experiments/<slug>/<YYYY-MM-DD>/` with a single canonical `REPORT.md` (using
  the standard 6-section template), compact `summary.json`, and raw JSONL/CSV
  measurements. Never commit private household/HA outputs, credentials, or
  duplicate per-run copies of shared scripts; keep large model weights on
  `ailab-ubuntu` outside the repo and report disk usage + cleanup status.
- **Restoration:** Keep production aliases unchanged during benchmarks, restore
  the exact baseline backend, and verify normal `home-hermes` plus
  embedding/ASR/TTS health afterward unless Daniel explicitly approves a switch.

## DNS Flow

`service.kirelabs.org` → Pi-hole CNAME to `target` host → host A-record (`*.lan`) → Caddy on `homelab-nuc` → container port.

## Network and T3 diagnostics

- Establish the execution host and live gateway topology first. Beryl is the LAN
  gateway; Vodafone cable Homebox is upstream (DS-Lite). LTE is disconnected.
  Home internet uses Vodafone directly; do not restore the retired Dashserv exit
  selection, native IPv6 exit bypass or NUC MTU clamps. Historical incident
  reports describe the former LTE topology.
- Check router-originated, LAN-host and container IPv4/IPv6 separately with
  bounded probes. Preserve Tailscale NAT, subnet routes and native IPv6.
  For Cloudflare Tunnel use `nc -4 -zvw3 region1.v2.argotunnel.com 7844`.
- Beryl local DNS and Tailnet-to-LAN SNAT are managed by `roles/router_local_access/`
  via `router-local-access.yml`. Its DNS forwarders derive from `internal_dns_split_routes`,
  using LAN resolver addresses for local suffixes and preserving public exceptions.
  Keep the scoped Tailnet-to-LAN SNAT: Tailscale hosts reject CGNAT sources arriving
  on Ethernet. Verify router DNS and HTTPS from an external Tailnet host using the
  normal LAN-address DNS answer, then test the phone on WLAN with/without Tailscale
  and on cellular with Tailscale. A direct Tailnet-IP probe misses this failure.
- Router access already has a secure handover: inspect
  `roles/router_ipv6/files/reconcile.yml` and run secret-consuming operations on
  AI Lab through `op-sa`. Reuse its authentication for read-only diagnostics;
  never print credentials or run the reconciliation merely to inspect state.
- Prefer NUC DNS on homelab hosts/services; retain Pi only as a backup where
  appropriate. Check live `resolvectl` and Docker DNS settings, plus fresh DNS
  queries; container health alone does not establish upstream health. Shared
  resolver membership does not override static Netplan/Compose lists. Do not
  change records or monitors that intentionally target the Pi itself.
- T3: first run `docker exec t3-code t3 connect status`. Repair network access
  before authentication. After a restart, allow startup/recovery time and inspect
  registration logs before restarting again. `Unauthorized: Tunnel not found`
  is distinct from a port timeout. If recovery does not restore the link,
  `docker exec t3-code t3 connect link --headless` can reuse stored authorization;
  then restart only that container and verify status again. Do not delete `/data`,
  log out, or force a fresh login as the first response. A positive status verifies
  the tunnel check, not an authenticated interaction from another device.
- Keep T3 browser sandboxing enabled: non-root runtime and the role-managed
  AppArmor/seccomp profiles, never `--no-sandbox` or broad host sysctl changes.

## Quick Diagnostics

```bash
ssh root@homelab-nuc.lan "docker ps"
ssh root@homelab-nuc.lan "docker logs -f <container_name>"
curl -I https://<service>.kirelabs.org/health
ssh root@homelab-nuc.lan "docker logs litellm-proxy-container 2>&1 | grep -Ei 'mcp|allowlist|timeout'"
```

## Inventory

Use [inventory](inventory) for current addresses and SSH users, and
[setup.yml](setup.yml) for the roles assigned to each host group.
