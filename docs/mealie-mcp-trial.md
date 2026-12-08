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

## Retirement preflight, 2026-12-08

Retirement is blocked; do not remove `mealie` yet. A fresh local key inventory
found the four expected recipe consumers (main Hermes, Hausfee, Sabine and Local
Hermes), no additional directly declared legacy recipe grants, with complete key
pagination. This does not inventory indirect team-only grants or every external
client. Main Hermes has a scheduled-job file referencing Mealie; its job semantics
and migration have not yet been verified. Local scheduled jobs remain unaudited.

The latest matching Hausfee DM image tool result at 13:09 UTC identifies
`mealie_set_recipe_image_from_url`, the old rldiao URL-import operation. Its result
contains an image field and no error marker. This establishes the invoked route,
not an independent image-byte readback. Hausfee's current configured local
selection still names `mealie_trial`. Therefore the successful report must not be
used as proof of the new binary PUT tool or of every existing session having
adopted the new tool inventory.

Additional concrete retirement dependencies:

- `roles/llm_tools/files/mealie-image-upload.py` reads its backend credential and
  origin from `mcp_servers.mealie.env`; removing that entry breaks the existing
  dedicated direct uploader. Preserve credentials and migrate that lookup before
  deleting the registration.
- The scoped trial deployment preflight also deliberately reads the old entry.
- Local Hermes has an explicit `create_mealplan_bulk` permission. The replacement
  exposes individual meal-plan POST operations but no matching bulk operation;
  equivalent multi-call behavior and partial-failure semantics are unverified.
- Existing shared skills and the main scheduled workflow have not been migrated.
  They remain owned by the parent; no instructions or schedules were changed here.

No additional consumers were switched during this preflight. Existing registrations,
permissions, services, recipes and SSRF controls were retained.

### Mapping for the parent-owned shared skill

These are upstream tool suffixes; retain the actual discovered gateway prefix.
Arguments must come from the new tool schema, not from renaming old calls.

| Old suffix | New suffix | Qualification |
| --- | --- | --- |
| `mealie_get_recipes` | `mealie_trial_list_recipes` | Native read tested; pagination uses `perPage` |
| `mealie_get_recipe` | `mealie_trial_get_recipes_by_slug` | Declared mapping; per-consumer call still required |
| `mealie_get_categories` | `mealie_trial_list_organizers_categories` | Native read tested |
| `mealie_get_all_mealplans` | `mealie_trial_list_households_mealplans` | Native read tested |
| `mealie_get_todays_mealplan` | `mealie_trial_list_households_mealplans_today` | Schema mapping |
| `mealie_create_mealplan` | `mealie_trial_create_households_mealplans` | Write parity not exercised |
| `mealie_update_mealplan` | `mealie_trial_update_households_mealplans_by_item` | Write parity not exercised |
| `mealie_delete_mealplan` | `mealie_trial_delete_households_mealplans_by_item` | Write parity not exercised |
| `mealie_create_mealplan_bulk` | No single-operation equivalent verified | Retirement blocker |
| `mealie_set_recipe_image_from_url` | `mealie_trial_create_recipes_by_slug_image` | URL import, not byte upload; normal SSRF applies |
| `upload_recipe_image_file` | No safe native byte-upload equivalent verified | Keep excluded |
