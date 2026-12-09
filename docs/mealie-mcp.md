# Mealie MCP (better-mealie-mcp)

`mealie` is the only Mealie MCP server. It runs
[djwmarcx/better-mealie-mcp](https://github.com/djwmarcx/better-mealie-mcp) at commit
`e3d92af177655d2c63209e7f049b7fcb9e62e588` with its frozen dependency lock (FastMCP
4.2.6) on Python 3.14, as stdio inside the local LiteLLM proxy. The previous
`rldiao/mealie-mcp-server` and the parallel `mealie_trial` pilot were retired on
2026-12-09.

## Ownership

| What | Where |
| --- | --- |
| Server, credential reference, API tag groups, 27-operation allowlist | `litellm_mcp_servers.mealie` in `roles/llm_tools/defaults/main.yml` (site `local`) |
| Recipients (`recipes`) and Local Hermes' meal-plan tool subset (`recipes_mealplan`) | `group_vars/all/access.yml` |
| Pinned build, gateway cutover, recipient grants, Hetzner Hermes selection | `mealie-mcp.yml` |
| Runtime image name | `litellm_mcp_runtime_image` / `litellm_proxy_runtime_image` in `group_vars/litellm_local.yml` |
| Agent workflows | `agent-skills`: `deployments/mealie/{hausfee,local}` via `mealie-skills.yml`; Sabine uses the shared family skills |

`recipes` grants Daniel's Bare Metal Hermes, Hausfee, Sabine and Local Hermes.
Local Hermes additionally has `recipes_mealplan`, which limits it to recipe,
category and tag reads plus meal-plan management. There is no batch meal-plan
create; agents create entries one by one and read back the plan.

## Deployment

The local proxy keeps its frozen runtime (Wolfi package installs fail), so do not
activate Mealie changes through a broad `llm-tools` deployment. The playbook
stages are idempotent and refuse Compose drift:

```sh
uv run ansible-playbook mealie-mcp.yml                      # build runtime image if missing
uv run ansible-playbook mealie-mcp.yml --tags cutover --check
uv run ansible-playbook mealie-mcp.yml --tags cutover        # catalog entry + image, recreates only litellm-proxy
uv run ansible-playbook mealie-mcp.yml --tags grant --check
uv run ansible-playbook mealie-mcp.yml --tags grant          # only recipe recipients and their teams
uv run ansible-playbook mealie-mcp.yml --tags hermes --check
uv run ansible-playbook mealie-mcp.yml --tags hermes         # Docker selection header, Bare Metal filter
uv run ansible-playbook mealie-skills.yml
```

The image extends the previous frozen runtime
(`sha256:8db2589e2be6…`) with `/opt/better-mealie`; older runtime files in that
base stay unused. The cutover keeps the same household credential and origin,
saves the previous config/Compose root-only as `mealie-cutover-before-*` under the
LiteLLM config root and rolls back automatically when readiness or the image check
fails. The grant stage passes only MCP permissions of recipe recipients, so pending
unrelated key or model drift is not applied.

Hermes Docker key synchronization (`roles/hermes_docker/tasks/litellm_keys.yml`,
`hausfee.yml`) grants only access groups the target gateway reports via
`/v1/mcp/access_groups`, matching `scripts/reconcile_access_policy.py`. `recipes`
therefore exists only on the local gateway's keys.

## Limits

- `update_recipes_by_slug_image` now uses an operator-owned FastMCP startup override
  (`roles/mealie/files/image-upload.py`), preserving the pinned upstream source.
  It accepts plain base64 PNG/JPEG, validates actual decoding, slug, size (3 MB),
  pixels (25 MP) and frame count, and sends a real filename/byte multipart part.
  It pins the existing HTTPS origin and rejects redirects. No path/URL input.
  The existing 4 MiB MCP request-body protection remains unchanged; base64 overhead
  means larger raw images cannot be sent directly.
- Household writers can use the installed `$HERMES_HOME/bin/mealie-image-mcp`
  caller (deploy with `mealie-image-mcp-client.yml`), which reads the explicitly
  selected local image and supplies base64 inside the process, never via model text.
  It calls MCP with the runtime's existing identity, not the Mealie API.
  Local Hermes retains its 11-operation read/meal-plan allowlist and no image writes.
- No admin, auth, user, sharing, export or file-path operations are allowed.

## Verification on 2026-12-09

Each consumer listed tools through `https://litellm.kirelabs.org/mcp/` with its own
key and called `list_recipes`: Hausfee and Sabine 26 tools, Local Hermes exactly
its 11 granted tools, all reads successful, no legacy or `mealie_trial` names.
Bare Metal's native `hermes mcp test litellm_local` discovered the same 26 tools.
Anna's key received HTTP 403. A second `--tags grant --check` reported no changes.
Existing chats may keep their old tool snapshot until the next session.

## Rollback

Restore the private `mealie-cutover-before-*` config and Compose pair and recreate
only `litellm-proxy`. Then revert the policy/catalog commit and rerun the `grant`
and `hermes` stages. The legacy rldiao runtime files remain in the base image.

## Multipart verification, 2026-12-09

Native Hausfee and bare-metal MCP client uploads on private disposable recipes succeeded. Tests covered an
8464-byte PNG and a 2360312-byte PNG. Independent authenticated recipe and media
readback returned 200; decoded WebP retained the test color within one channel
value. Mealie resized 1600x1200 to 1024x768. All fixtures were deleted and 404
confirmed. A larger 5761708-byte raw image exceeded the unchanged gateway body
limit (413); the caller and tool now reject above 3 MB before upload.

Fresh identities: Hausfee, Sabine and bare metal each saw 27 operations including
PUT; Local saw 11 without recipe/image writes. Sabine retirement is a separate
owner task; this run neither retires her instance nor copies her data. The helper
was initially installed there before that steering, and no further rollout targets
her. Old rldiao runtime files remain only as rollback material; the live catalog
has zero legacy commands and no `mealie_trial` registration.
