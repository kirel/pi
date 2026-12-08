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
| Server, credential reference, API tag groups, 26-operation allowlist | `litellm_mcp_servers.mealie` in `roles/llm_tools/defaults/main.yml` (site `local`) |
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

- `update_recipes_by_slug_image` stays excluded: the upstream schema sends Base64
  as a multipart text field, not image bytes. URL image import
  (`create_recipes_by_slug_image`) applies Mealie's normal SSRF restrictions.
  Binary uploads use the separate SSH helper (`docs/mealie-image-upload.md`).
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
