# LLM Tools Role

This role deploys the user-facing and middleware parts of the LLM stack on the `litellm_local` inventory group (AI Lab). GPU inference also runs on `ailab-ubuntu` via the `llm_inference` role.

## Deployed by this role

- **LiteLLM Proxy** (`litellm-proxy-container`): OpenAI-compatible API and admin UI on `{{ litellm_proxy_port }}` / `https://litellm.kirelabs.org`.
- **LiteLLM Postgres + Redis**: database and cache for LiteLLM, managed in the same Compose project.
Open WebUI was retired at Daniel's request on 2026-10-31. The role removes its
container; its database/uploads under `{{ open_webui_config_folder }}` remain
for recovery. The legacy DNS/proxy and Pocket ID registration are retained
pending separate scoped cleanup; they no longer provide a running WebUI.
- **Google Workspace MCP** (`google-workspace-mcp`): streamable HTTP MCP server on `{{ google_workspace_mcp_port_host }}` / `https://google-workspace-mcp.kirelabs.org`.
- **NUC Autoheal** (`nuc-autoheal`): watches unhealthy containers across the NUC
  (`AUTOHEAL_CONTAINER_LABEL=all`), owned by `roles/nuc_autoheal`, retaining its `litellm` Compose
  project and `autoheal` service on the NUC. It excludes Gluetun as described below.

The old standalone `mcp-proxy` container is no longer deployed. MCP servers are defined in `litellm_mcp_servers` in [defaults/main.yml](defaults/main.yml). The LiteLLM template, image preinstalls and stdio allowlist are generated from that catalog; add servers there, not directly in the template.

### OpenWish personal read pilot

The local catalog entry uses LiteLLM's management API. The proxy loads it
from its database, so never add a second YAML server. The explicit tag
reconciles this server and one unified access group without a restart.
The key is selected by exact alias and checked against its team and SSO
subject. Team grants would also reach other keys. OAuth credentials belong
to a user and server pair, independently of the key name.

```sh
uv run ansible-playbook setup.yml --limit litellm_local --tags openwish-mcp --check
uv run ansible-playbook setup.yml --limit litellm_local --tags openwish-mcp
```

Sign in with personal Pocket ID at
[Integrations](https://litellm.kirelabs.org/ui/chat/integrations/), then select
MCP Servers → openwish → Connect. OpenWish redirects to the gateway's
`/callback`, which returns to `/ui/mcp/oauth/callback`. The user chooses
the lists. The gateway restricts the native scope to the two read tools.
Keep the OpenWish selector separate. Including an unconnected OAuth server
in mixed discovery can return 401 for the entire request.

After consent check `/mcp-rest/tools/list?server_id=openwish` with the
personal key, and confirm the other agents still receive 403. Then check
isolated native discovery using `x-mcp-servers: openwish`. The bare-metal
client configuration remains user-managed. No agent restart is part of
this role. For rollback disconnect in Integrations first, then run the
same tag with `-e openwish_mcp_action=withdraw` in check mode before
applying it. Withdrawal removes the dedicated group and server.


## NUC Autoheal and the Gluetun exception

The `autoheal` service watches the whole NUC, not just this Compose project.
The [qBittorrent template](../qbittorrent/templates/docker-compose.yml.j2) sets
`autoheal: "False"` on Gluetun: the installed selector compares this exact,
case-sensitive string even with `AUTOHEAL_CONTAINER_LABEL=all`. Gluetun already
retries failed VPN connections internally; external container restarts interrupt
that recovery. Keep its healthcheck, internal retries, kill switch and Docker
restart policy enabled. Tradeoff: an unhealthy Gluetun process that hangs without
exiting is monitored but no longer restarted by Autoheal. qBittorrent and port-sync
retain their existing checks for stale VPN namespace attachments.

For a targeted rollout, capture current image IDs and use `--pull never --no-build`;
the normal qBittorrent role uses `pull: always`. Recreate dependent containers when
Gluetun's ID changes and verify all three network namespace inodes match. Rename
the existing watcher with `docker rename litellm-autoheal nuc-autoheal`, preserving
its ID, configuration and Compose service ownership; never run a second watcher.
Verify no monitoring or runtime callers depend on the old name first.

**Preserving VueTorrent without downloads:** Compose's no-pull option does not
control LinuxServer Docker Mods. For the scoped 2026-10-31 rollout, the existing
`/modcache/vuetorrent.vuetorrent-lsio-mod.latest.tar.xz` was copied locally and its
SHA-256 checked against the installed mod marker. All 297 archived files matched
the installed `/vuetorrent` tree (version 2.36.1). The installed `/docker-mods`
script supports `DOCKER_MODS_SIDELOAD=true`, which bypasses registry requests.
The temporary rollout Compose uses `DOCKER_MODS=vuetorrent-preserved` and that
sideload flag. After `compose create --pull never --no-build`, copy the archive to
`/mods/vuetorrent-preserved.tar` in the stopped qBittorrent container, then start.
This changes neither the image nor the qBittorrent config/download bind mounts.
The sideload environment and archive remain in this container for safe restarts;
the normal repository template retains its existing online mod configuration.
A future recreation must repeat preservation to retain the no-upgrade guarantee.

The private NUC directory `/root/autoheal-rollout-20261031` retains the exact-image
Compose, image/container baseline, mod archive/tree and stopped qBittorrent config
backup. Do not print the config backup. Rollback/recreation can reuse the same
local archive and pinned Compose; no cache service or role redesign is needed.

After rollout, read back the label and watcher selector, assert unchanged image
IDs and exactly one watcher, then check container health, fresh WireGuard
handshake/transfer, VPN DNS/HTTPS and Proton egress, OUTPUT DROP, qBittorrent HTTP,
and its forwarded port/interface. Do not induce a network outage for this check.
Rollback removes only the Gluetun label, uses the same images/mod, and rebinds
dependent namespaces as needed. To undo the rename, restore the old name in this
role and rename the same watcher back. Router NAT is unrelated to this rollback.

Validated live on 2026-10-31 at 07:25 UTC after the scoped rollout:

- `docker compose -p qbittorrent -f /root/autoheal-rollout-20261031/compose.json
  create --pull never --no-build --force-recreate`, local mod copy, then `start`.
  Autoheal was stopped during recreation and the same container renamed/restarted.
- The private `verify.py` compared all image IDs, watcher ID/configuration,
  dependent network namespace bindings and all 297 VueTorrent files: all matched.
  No unrelated container ID/start time changed. Four target containers were healthy.
- Running the installed Autoheal label selector against Gluetun returned zero
  candidates; the exact live label was `False`. Only `nuc-autoheal` existed.
- WireGuard handshake at 07:25:12 UTC; a probe at 07:25:50 increased RX/TX by
  4352/1984 bytes. VPN DNS over UDP/TCP and HTTPS succeeded; egress was Proton.
- Namespace `iptables -S OUTPUT` retained DROP. qB HTTPS returned 200 and its
  unauthenticated LAN API 403. API preferences and Gluetun agreed on port 35211,
  interface `tun0`, UPnP disabled. VueTorrent remained version 2.36.1.

These are point-in-time checks, not a synthetic-outage recovery test or an
interactive authenticated UI test. The normal Ansible deployment still has its
existing pull policy; do not use it as a no-upgrade rollback shortcut.

## Related roles

- `llm_inference` on `ailab-ubuntu`: builds and runs **LlamaSwap** with backends selected in [the model configuration](../../group_vars/all/llms.yml). LiteLLM routes local models to `http://{{ llm_inference_host }}:{{ llamaswap_port }}/v1`.
- `llm_observability` on `homelab-nuc`: deploys **Arize Phoenix**. LiteLLM sends traces with the `arize_phoenix` callback to `{{ phoenix_host_for_litellm }}`.

## Architecture

```mermaid
graph TD
    subgraph "Host: ailab-ubuntu GPU server"
        LlamaSwap["LlamaSwap / configured backends"]
    end

    subgraph "Host: homelab-nuc"
        LiteLLM["LiteLLM Proxy<br>port 4000"]
        Phoenix["Arize Phoenix<br>UI 6006 / OTLP gRPC 4317"]
        WorkspaceMCP["Google Workspace MCP<br>host port 8014"]
        DB[(Postgres)]
        Redis[(Redis)]
    end

    Agents["Agents / API clients"] --> LiteLLM
    LiteLLM --> LlamaSwap
    LiteLLM --> CloudAPIs[(Cloud APIs)]
    LiteLLM --> Phoenix
    LiteLLM --> DB
    LiteLLM --> Redis
    Client["MCP Client"] --> WorkspaceMCP
```

## LiteLLM configuration

`templates/litellm_config.yaml.j2` renders:

- local LlamaSwap base models and explicit behavioral variants from `group_vars/all/llms.yml`; public `home-*` names are mapped through `model_group_alias`;
- local model metadata for `/model/info`, including capability flags and context limits (`context_window`, `max_context_tokens`, `max_input_tokens`, `max_output_tokens`);
- cloud models using vaulted provider API keys;
- fallbacks from `litellm_fallbacks`;
- MCP server definitions from `litellm_mcp_servers`.

If `/health/readiness` reports `Not connected to the query engine`, restart `litellm-proxy-container`; this usually triggers the Prisma migration path.

## Deployment

```bash
uv run ansible-playbook setup.yml --tags llm-tools --limit homelab
```

Deploy related pieces with:

```bash
uv run ansible-playbook setup.yml --tags llm-inference --limit ailab_ubuntus
uv run ansible-playbook setup.yml --tags llm-observability --limit homelab
```

## Request logging

Prompt storage and spend-log retention are configured in
[templates/litellm_config.yaml.j2](templates/litellm_config.yaml.j2), under
`store_prompts_in_spend_logs` and `maximum_spend_logs_retention_*`. Review these
settings when investigating requests or changing retention: spend logs can
contain prompt content. The template records the investigation context; do not
assume a setting marked temporary has already been disabled.


## Local gateway ownership after the AI Lab move

Use `uv run ansible-playbook setup.yml --tags llm-tools --limit litellm_local`.
The site selection and frozen migration runtime are in `group_vars/litellm_local.yml`.
Upgrade the runtime separately; clear/update the frozen runtime override when
deliberately rebuilding the image. Local catalog, alias and access-policy
playbooks target the same inventory group.

Caddy, DNS, Pocket ID, Phoenix and NUC-wide autoheal remain on the NUC.
Pocket ID's client secret is read privately from that host during deployment.
The destination CA directory contains public certificates only. Google Workspace
OAuth state and its existing uv cache are persisted below the LiteLLM directory.

The migration preserves the five source containers stopped with restart disabled
and source data untouched for recovery. Private manifests and the pre-move database
dump are under `/root/litellm-move-20261108` on the NUC. The initial exact-runtime
Compose manifest is `{{ config_root }}/litellm/compose.json` on AI Lab (0600).
Do not expose either manifest: they contain environment credentials.
For rollback, stop the destination before starting the source, reconcile any
post-cutover database writes, restore service targets, and deploy Caddy + Pi-hole.
Never run both copies as independent writable production gateways.

The role also owns `litellm-local-backup.timer`: it exports a consistent PostgreSQL
dump, current runtime metadata, configuration, public CA files and Google OAuth
state into the existing NUC Borg source tree before the nightly jobs. The export
uses the existing personal SSH access on AI Lab; failures fail the systemd unit.
The migration's initial export and archive contents were checked; a full restore
and interactive Google/Pocket ID login were not exercised.
