## Official dev.2 base and completed T3 move, 2026-10-31

Current local runtime uses official `ghcr.io/berriai/litellm:v1.109.0-dev.2`
pinned to index digest `sha256:8a1e132563ef9cae391f0518f652eb7c643fac39ded5c40a0106ee3e06945986`.
Its Python package reports 1.109.0. No custom OAuth patch is included.
Final derived image: `sha256:04ea95dee8cc7e9d5a70d6fd533bc2ff0e05eb402addaab8ae366fbce5ac2e44`.
Remote LiteLLM's version/image was not upgraded.

Normal MCP-package rebuilding failed repeatedly during Wolfi APK extraction
with I/O errors; the host had sufficient disk/inodes. To preserve working
packages exactly, the local Dockerfile uses a frozen MCP-runtime donor image
`local/litellm-mcp-runtime:20261031` (existing image 616a6b99...), copying only
Immich's uv environment and ComfyUI's npm package directory into the official
base. No old LiteLLM application or OAuth patch is copied. The final build ran
without network. Keep that local donor image until normal package builds are
available; do not prune it. The role rejects other stdio server selections in
this mode. Package/version changes require refreshing the frozen runtimes.

The new version requires process env `LITELLM_ENABLE_MCP_STDIO=true`.
It is now set in the owning role and live container; the existing command
allowlist remains. One attempted environment transfer did not set it, caught
by inspect and empty discovery; corrected before acceptance. HTTP-only MCPs
were unaffected. Rationale and intentional breaking change:
https://github.com/BerriAI/litellm/pull/44066 .

Validation: eight isolated OAuth permission tests; upstream self-scoped rule
present and old patch marker absent; 13 repo tests plus syntax/diff checks.
Live T3 and HA reads, local home-hermes chat, and Immich get_statistics returned
HTTP 200 without tool error. ComfyUI call_tool/get_system_stats (action stats)
also returned HTTP 200, isError=false. Immich discovery returned 94 tools and ComfyUI
compact discovery three wrapper tools. Coding credential without code-group
permission remains denied T3 with 403. Public/local readiness is 200.

Daniel's local T3 OAuth authorization now works with the actual Hermes key.
Main Hermes moved only `t3_code` from remote to local MCP selection using native
config setters; one personal daniel-homelab skill reference was adjusted.
Gateway/dashboard restarted. Native local T3 discovery and environment read
were exercised; REST T3 read explicitly returned isError=false. The remote
T3 catalog entry was then removed with a scoped reconciliation; upstream OAuth
rows were retained. No other remote server fields changed.

Backups and rollback:
- Local `/home/nuc/config/litellm/dev2-candidate/`: private consistent DB dump
  (pg_restore catalog readable), previous config, container inspect, Dockerfile,
  build/check/cutover scripts. Schema in the actual image matches the inspected
  tag; compared with the previous image, changes are additive only.
- Preferred local rollback container: `litellm-proxy-container-before-dev2`
  (previous working patched version). Stop/remove only the replacement, rename
  retained previous container, start it. Do not blindly restore an old DB dump;
  no DB rollback was performed or tested. Intermediate stopped containers are
  also retained, not running duplicate gateways.
- Main Hermes `~/.hermes/backups/20261031-t3-local-cutover/`: config and changed
  skill. Restore only relevant selection/reference if rollback is needed.
- Remote `/opt/litellm-remote/config.before-mcp-catalog-atbnjyqw.yaml`: restore
  only T3 entry if needed, never overwrite evolved DB/OAuth state.

Owning files: local defaults, Dockerfile template and tasks; homelab's frozen
runtime selection; Dashserv's T3 removal list. DNS/ingress, CPA/keeper and
unrelated work remain untouched. DIYFPV/Regfish still retain local compatibility
entries because their earlier remote tests failed; this upgrade does not close
those blockers. No media generation/write test was performed.

Earlier sections below are historical.

## Local OAuth viewer fix, 2026-10-31

Official release recheck: stable v1.106.6 still lacks the self-scoped credential
route exception. Development prereleases v1.109.0-dev.1 and dev.2 include it;
v1.108.0-rc.1 does not. Main also includes it. Daniel authorized the small
compatibility build if no stable release contains the fix.

Local layer built from the exact existing image
`sha256:42a9a6edd8ffe4abb5683067d41b6542d08fb1c904181df0600f45915a6c5afe`,
without pulls/upgrades, with RUN networking disabled. Uses the same patch as
remote, `roles/litellm_remote/files/mcp-oauth-viewer-fix.py`; the local owning
Dockerfile/tasks now include it for subsequent deployments. No duplicated patch.
Patch permission tests passed. Initial bare-ID FROM was rejected as a registry
name; no image downloaded. Local tag fixed resolution. LiteLLM price-map network
attempts were blocked and the bundled fallback was used during build.

New image: `local/litellm-local:1.103.0-mcp-oauth-viewer`, digest
`sha256:616a6b99b997820aa2c1db3af54e638554dd5cd1f16b6a4a7a151bf9ee0e19e8`.
Private runtime backup: `/home/nuc/config/litellm/oauth-viewer-fix/before-container.json`.
The narrow Docker API cutover preserves environment, command, mounts, ports,
limits and networks from the existing container; only Image changes. Old stopped
container: `litellm-proxy-container-before-oauth-fix`. Rollback: stop/remove only
the replacement, rename the retained container to `litellm-proxy-container`,
start it. No database restore. Do not deploy the old and new containers together.

Sources: https://github.com/BerriAI/litellm/releases/tag/v1.106.6 and
https://github.com/BerriAI/litellm/blob/main/litellm/proxy/auth/route_checks.py

# Current migration status: AI-Lab T3 to local LiteLLM

2026-10-31: `t3-mcp.yml` now adds only the central AI-Lab T3 definition to
local LiteLLM, with a private config backup and a restart of the existing proxy.
No image build/pull or OAuth-state transfer. The site owner is `local`.
The remote entry is temporarily retained until Daniel authorizes locally and
an actual Hermes read succeeds; client selection remains remote until then.

Local client registration subsequently completed through the native admin
`POST /v1/mcp/server/oauth/3cc924ee716bc371375d59f4fae4fd35/register` endpoint:
HTTP 200, public PKCE client present, redirect
`https://litellm.kirelabs.org/callback`, authorization-code grant and auth method
`none`. No remote credentials copied. Both installed packages report 1.103.0;
this does not imply identical patched source. User authorization is still pending.

Open https://litellm.kirelabs.org/sso/key/generate as Daniel, then connect
`t3_code` in Integrations/MCP. The local viewer-role OAuth save path has not
yet been verified; the old remote-only compatibility image is not deployed
locally by this playbook. Do not widen roles or copy credentials if saving fails.

Multiple instances: `t3_code` retains the existing AI-Lab identity for stable
references. A future Dashserv T3 instance requires its own catalog entry,
endpoint and OAuth registration, e.g. `t3_dashserv`, owned by remote LiteLLM.
Do not replace the AI-Lab URL under its existing identity.

Local backup: `/home/nuc/config/litellm/config.before-local-t3-s9n1ma4b`.
Rollback: remove only the newly added local T3 entry and restart the local proxy;
remote state and clients are untouched. Preserve any newer local config changes.

The remainder records the earlier remote setup and is historical.

# T3 Code through LiteLLM

The central `litellm_mcp_servers.t3_code` definition uses the native HTTP MCP
endpoint at `https://t3-ubuntu-ailab.kirelabs.org/mcp`, OAuth authorization code
with PKCE, and the existing `code` access group. No additional MCP container is
needed. T3 remains a home-hosted dependency even when accessed through Dashserv.

Bare-metal Hermes currently connects to `https://litellm-remote.kirelabs.org/mcp/`.
That gateway is an independent snapshot. `t3-mcp.yml` reconciles only the T3 entry
from the central catalog into its configuration, preserving other entries.

```bash
uv run ansible-playbook setup.yml --tags llm-tools-config --limit homelab
uv run ansible-playbook t3-mcp.yml
uv run ansible-playbook litellm-remote-sso.yml
```

The last playbook registers the additional remote callback on the existing
Pocket ID LiteLLM client and configures the remote proxy with the same OIDC
identity mapping. It transfers the existing client secret with Ansible logging
and diffs disabled. The remote Compose file stays root-only. Local admin login
at `/fallback/login` remains available; Pocket ID sign-in depends on the home
Pocket ID service. Existing API-key calls do not require an interactive login.

## Personal authorization

1. Open https://litellm-remote.kirelabs.org/sso/key/generate and sign in as Daniel.
2. In Integrations/MCP, connect `t3_code`.
3. Approve the T3 authorization page using an existing T3 browser session or a
   pairing code. Start with **Read-only** for verification. Starting or steering
   threads requires a separately selected operating permission ceiling.
4. Verify an actual read through bare-metal Hermes after approval.

The existing `hermes` key belongs to Daniel's Pocket ID subject and the
`hermes-baremetal` team. Both key and team already have `code`. LiteLLM stores
the upstream OAuth grant by `(user_id, server_id)`, so other permitted keys
belonging to the same user share it. The NUC and remote databases do not share
new OAuth grants; authorize the gateway Hermes actually uses.

Remote T3 server ID: `3cc924ee716bc371375d59f4fae4fd35`. Its public PKCE client
registration was bootstrapped through LiteLLM's admin OAuth registration API;
the registration is stored in LiteLLM's database, not in Ansible.

T3 currently issues a 30-day MCP grant and supports neither `client_credentials`
nor a refresh-token grant. Reconnect when it expires. Ordinary T3 API bearer
sessions are not interchangeable with externally authorized MCP sessions.

## LiteLLM 1.103.0 viewer-role compatibility

Daniel's `proxy_admin_viewer` UI session could exchange the T3 authorization code,
but saving the resulting personal credential returned 403 ("Failed to store
oauth credential"). The token was not persisted and Hermes continued to get 401.

`t3-mcp.yml` builds a small compatibility layer on the existing remote snapshot
image. It backports the upstream method-scoped MCP OAuth self-service exception
for registration and saving/deleting the caller's own OAuth credential. The
existing endpoint checks still enforce server access and ownership; changing
another user's credentials requires full admin. No user role or key grant is
expanded. Build-time checks verify that shared server edits, key/team writes,
and unsupported methods remain denied.

Source: https://github.com/BerriAI/litellm/blob/dff474e450b9f8cf94d3fad508ab6c789528a63e/litellm/proxy/auth/route_checks.py

Remove this compatibility layer when the remote release includes the upstream
rule. The NUC image is unchanged. Existing snapshot image and data remain intact.
The 2026-10-29 source check found no such exception in stable `v1.106.6`,
`v1.105.7`, `v1.103.10`, or prerelease `v1.108.0-rc.1`; upgrading alone does not
resolve this failure. The compatibility image was deployed and a second run
reported zero changes. Build-time permission checks passed and readiness is 200.

## Verification on 2026-10-29

- Both gateways have the T3 configuration; remote reconciliation is idempotent.
- The real bare-metal Hermes credential can see the T3 server in the remote
  catalog; live key and team permissions match Daniel and `code`.
- Anna's real runtime key can still list models, cannot see T3, and receives
  `403 access_denied` on a direct T3 REST tool invocation.
- Remote readiness returns 200. SSO redirects to Pocket ID with the remote
  callback and `code_challenge_method=S256`; fallback login returns 200.
- After reconnecting with the compatibility image, the actual bare-metal
  Hermes credential successfully discovered 66 T3 tools over the configured
  remote `/mcp/` endpoint (HTTP 200, `x-litellm-api-key` admission).
- `t3_code-t3_environment_read` returned HTTP 200 with `isError: false`, the
  expected AI-Lab environment ID and T3 version `0.1.4-nightly.20261028.3814`.
  This verifies the authenticated Hermes-key -> remote LiteLLM -> T3 path.
  No threads were created or modified; write operations were not tested.

References:
- https://github.com/pingdotgg/t3code/blob/main/docs/user/outside-agents.md
- https://docs.litellm.ai/docs/mcp_oauth
- https://docs.litellm.ai/docs/mcp_per_user_auth

Local patch rollout completed: replacement image verified, internal and public
readiness HTTP 200. Live viewer route checks allow own OAuth credential POST;
key-update and team-permissions-update remain HTTP 403. Ansible syntax and diff
checks passed. Daniel must retry his personal OAuth authorization; no successful
credential save or subsequent T3 Hermes call is claimed yet.
