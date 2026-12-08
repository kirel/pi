# Hausfee Mealie MCP trial

The existing `mealie` (rldiao) server remains operational. Only Hausfee receives
`recipes_hausfee_trial`, exposing the parallel `mealie_trial` namespace. The central
policy hides `mealie` from Hausfee's local discovery; other consumers keep it.
The shared skills are deliberately unchanged.

## Ownership and deployment

- `roles/llm_tools/defaults/main.yml`: server, HTTPS origin, server-side Vault
  credential, API groups and explicit 26-operation allowlist.
- `group_vars/all/access.yml`: exclusive Hausfee membership and discovery exclusion.
- `group_vars/litellm_local.yml`: additive frozen runtime image.
- `mealie-mcp-trial.yml`: reproducible pinned build, scoped registration, two-object
  grant reconciliation and Hausfee-only selection. Invoke stages separately:

```sh
uv run ansible-playbook mealie-mcp-trial.yml
uv run ansible-playbook mealie-mcp-trial.yml --tags register --check
uv run ansible-playbook mealie-mcp-trial.yml --tags register
uv run ansible-playbook mealie-mcp-trial.yml --tags grant --check
uv run ansible-playbook mealie-mcp-trial.yml --tags grant
# First verify native Hausfee discovery and read calls against mealie_trial.
uv run ansible-playbook mealie-mcp-trial.yml --tags cutover --check
uv run ansible-playbook mealie-mcp-trial.yml --tags cutover
```

The build uses [djwmarcx/better-mealie-mcp](https://github.com/djwmarcx/better-mealie-mcp)
commit `e3d92af177655d2c63209e7f049b7fcb9e62e588`, its frozen dependency lock
(FastMCP 4.2.6), and Python 3.14. The package/spec version is 3.32.0; this is not
an assertion about the installed Mealie application's version. The upstream
checkout defaults to Python 3.15; the supported 3.14 interpreter is selected
explicitly. No upstream code is patched.

The additive image preserves the exact pre-trial proxy and all older MCP runtimes.
The registration step refuses Compose drift, preserves all existing services,
models, credentials, mounts and networks, and only recreates `litellm-proxy`.
Root-only backups precede changes, and failed readiness restores the immediately
preceding config and Compose file. Re-running registration/grants/selection is
idempotent. Do not run a broad `llm-tools` deployment to activate this pilot.
The existing frozen-runtime boundary remains; rebuilding against a different
proxy base is a separate upgrade.

After selection, use Hermes' native `reload.mcp` with confirmation while sessions
are idle. Do not send a test message into a household conversation. Existing
lazy sessions may advertise no tools until their next agent build; test the native
registry/handlers in the same container identity and distinguish this from a
model-generated action in Telegram.

## Image upload limitation

`update_recipes_by_slug_image` is intentionally **excluded**. Its native schema
accepts `image: string`. Testing the actual FastMCP handler with an intercepted
HTTP transport showed multipart text with no `filename` and unchanged Base64,
not decoded image bytes. Therefore no successful binary upload or image readback
is claimed, and no disposable recipe was created solely for a known-invalid
upload. The existing URL-image method retains Mealie's normal SSRF restrictions.
A real byte-upload solution requires an upstream-supported binary MCP contract;
a server-local path or a raw Base64 text field does not provide it.

## Verification on 2026-12-08

- Actual native Hermes registry and handlers, UID 10000 in Hausfee: 26 trial tools,
  no old Mealie tools, no duplicate names; recipe/category/meal-plan reads passed.
- Same test with the effective full local selection passed, retaining other local
  servers. Native gateway reload returned success for the idle sessions.
- Sabine retained all 27 old Mealie tools and a successful recipe read; explicitly
  selecting the trial with her credential exposed zero trial tools.
- Hausfee's native Shopping snapshot passed. The local proxy was recreated twice
  (initial registration, then executable-basename allowlist correction); no Hermes
  container or other service was restarted.
- Access-policy tests cover exclusive membership, discovery and sensitive-operation
  exclusions. No existing recipes, OAuth, shared skills or network protections changed.

## Rollback

The immediate user-facing rollback is to restore Hausfee's local selection from
`mealie_trial` to `mealie`, then run native MCP reload. Both servers remain available
and this requires no proxy restart. Make the same choice declarative by replacing
Hausfee's discovery exclusion with `mealie_trial`; retain the old server's grants.
The pre-cutover config is saved privately inside Hausfee, but restore only the
selection field to preserve subsequent edits.

For full runtime rollback, first revert the Hausfee selection, then use the private
pre-trial config/Compose backup on the local gateway and recreate only its proxy.
Preserve later unrelated changes and reverse only the two added trial group grants.
Do not restore an entire older config over intervening operational work.
