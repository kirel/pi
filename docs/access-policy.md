# Central access policy

`group_vars/all/access.yml` owns separate login identities and client tool/model authorization.
It contains no credentials. Existing vault/1Password handovers, user OAuth tokens,
Pocket ID subjects, key aliases and team IDs remain intact.

- `clients`: concrete API clients, keyed by their existing LiteLLM key alias.
  `owner` is informational and never grants permissions.
- `client_groups`: explicit client membership mapped to capabilities.
- `capabilities`: MCP servers, per-tool restrictions and allowed model profiles.
- `login.identities` and `login.groups`: independent Pocket ID accounts and web-login groups.
- `login.service_groups`: OIDC admission. Callback URLs remain in `pocket_id.yml`;
  service routing, exposure and DNS remain in `services.yml`.
- `login.oauth_bindings`: explicit personal OAuth ownership for existing clients.
  This downstream authentication link does not inherit any model or MCP capability.
- `access_model_profiles`: allowed public model aliases. Routes remain in `llms.yml`.

`household_agents` contains `hermes`, `hermes-sabine`, and `hermes-multipurpose`.
The separate Pocket ID group `family` contains Daniel, Sabine and the existing
Hausfee login identity. Changing either membership never changes the other.
A chat sender is not automatically the LiteLLM authorization identity: requests
use the bot's key. Service clients such as Mealie AI retain their own narrow grants.

LiteLLM teams are enforcement boundaries. `team_clients` and the explicit shared
team ceiling preserve existing behavior. Both key and team restrictions apply;
model and MCP permissions remain independent. Unknown legacy clients stay excluded.

## Agreed onboarding and upgrade rules

Authorization follows client groups -> capabilities -> MCP servers/models. A new
server assigned to an existing capability is included for its existing recipients;
there is no separate per-client approval or duplicate server-grant list. A new
capability requires a deliberate group assignment. Explicit per-tool restrictions,
team ceilings, site ownership and downstream OAuth still apply.

When integrating a new MCP service, include Daniel's bare-metal Hermes in its
capability assignment by default. If that requires a new capability, update the
central admin-agent assignment as part of the integration. This is an onboarding
rule, not a background discovery job or unrestricted `allow_all_keys` setting.
Keep the existing `home_admin`/`home_control` distinction and manual Craft setup.

Additional Docker Hermes instances require an explicit client-group assignment;
do not infer household or admin access from their deployment host or owner.
The local AI-Lab Hermes stays deliberately small for local models, including its
simpler Home Assistant MCP. Do not expand its toolset as a side effect of family
or cloud-agent changes. Its optional cloud model selection uses its explicit LiteLLM Remote provider;
it is an exception to the curated Docker Hermes policy below. The local default
and local-only model options remain unchanged.
The shared Hausfee may read, edit and delete the jointly
used photo/Notion content through the existing capabilities; infrastructure
administration remains separate. No additional client usage or cost limits are
requested; upstream provider quotas remain independent.

Remote model access policy (desired state): Daniel's coding agents (`pi-remote`,
`daniel-coding-agents`), bare-metal Hermes (`hermes`) and AI-Lab Local Hermes
(`hermes-ailab-local`) should inherit all current and future published remote
models, including native Claude subscription routes, without per-model grant
updates. Other Docker Hermes clients receive new models only by explicit grant.
This policy does not grant unrelated services new access. Selectability is not
an automatic change to defaults, fallback routes, MCP capabilities or providers.

## Consumers

Existing Hermes key/team definitions, model profiles, MCP server membership,
managed Docker discovery headers, Mealie AI grants, Pi model grants and Pocket ID
client admission resolve this policy through `filter_plugins/access_policy.py`.
Mealie's targeted MCP play derives recipients from the `recipes` capability.
The aliases in `litellm_family.yml` are compatibility projections, not a second
membership list. All managed Pocket ID memberships are reconciled exactly;
unrelated groups, account admin flags and passkeys are preserved.

Docker MCP discovery derives from granted capabilities and existing local/remote
server ownership. Sabine's direct Craft exception is explicit in
`discovery_exclusions`; it narrows discovery without changing her grants.
Daniel's manually managed Hermes configuration and personal OAuth credentials
remain manual. Effective gateway authorization still follows the policy.

## Check and apply

```bash
uv run python -m unittest tests.test_access_policy tests.test_litellm_mcp_sites
uv run ansible-playbook access-policy.yml --check
uv run ansible-playbook access-policy.yml
```

This play only uses existing LiteLLM keys/teams and Pocket ID group APIs. It never
creates keys, pulls images or restarts containers. It checks both gateways,
backs up changed grants privately on each gateway, checks for concurrent edits,
and verifies the readback. Repeating it should show `changed=0`.
It projects MCP and model grants onto the actual server/model catalog on each gateway:
absent servers have no tool restrictions to enforce there, and absent cross-site model names
are omitted without ever turning a restricted grant into an empty unrestricted list. Mealie
remains local and Todoist remote. It preserves unrelated permission fields and reports
unassigned live key aliases.
A newly introduced alias must be provisioned through its existing owning role
and secure key workflow first. Missing or ambiguous aliases fail closed.

A new MCP implementation still needs the owning catalog deployment. A changed
Docker discovery selection still needs the owning Hermes configuration workflow.
Changing OIDC admission still needs the scoped Pocket ID client reconciliation.
The access play does not redeploy those runtimes or overwrite manual configs.

Rollback a grant apply using the reported root-private `access-before-*.json`
backup and the same `scripts/reconcile_access_policy.py` on its gateway:
`--site local|remote --apply --restore /absolute/private/backup.json`.
The backup contains key identifiers; do not print it or commit it.
Pocket ID group changes similarly save `groups-before-*.json` under its private
configuration directory. Restore its recorded membership through the group API;
do not restore a whole identity database or reset passkeys.

## Explicit migration boundary

`unassigned_clients` records older clients awaiting confirmed ownership or a
separate service mapping. They are reported and never silently added to family,
renamed, revoked or deleted. Their historical teams are preserved too.
There is no claim that these legacy exceptions already follow the new policy.

The initial migration compares rendered permissions with a pre-edit source
snapshot. Separate live reconciliation handles existing source/runtime drift;
local and remote gateways retain their distinct model routes. Synchronizing a
model grant does not create that model route on the other gateway.

## Verification on 2026-11-07

- Rendered pre/post migration authorization compared across nine owning files:
  Ansible `ok=27`, `changed=0`, no failed assertions.
- Unit tests cover family isolation, service-owner non-inheritance, unknown
  identities/capabilities, conflicting tool allowlists, gateway selection,
  read-only Pocket ID checks and removal of stale managed group membership.
- Targeted live apply aligned ten local key/team model lists with the already
  declared profiles. Remote grants and Pocket ID memberships needed no change
  after accounting for the separate server catalogs.
- Subsequent `access-policy.yml --check`: local `changed=0`, remote `changed=0`.
- Sabine's real Hermes MCP client discovered 27 Mealie tools and successfully
  called `mealie-get_recipes`; Anna's equivalent request returned MCPError.
- Existing container IDs and the five local/six remote unassigned key records
  were unchanged. No service restart, model route change or credential rotation.
- Earlier rejected reconciliation attempts were rolled back; the reconciler now
  accounts for optional permission fields, stable server IDs and per-site catalogs.

The remaining legacy ownership questions are explicit migration exceptions,
not a claim of universal coverage or freshly verified downstream user OAuth.

## OpenClaw retirement

Daniel confirmed OpenClaw has been fully replaced by Hermes. `retired_clients`
keeps `Shrimp` and its same-team `daniels-productivity-system` key blocked on both
gateways. The reconciler checks the expected team before touching either alias;
missing retired keys are not recreated. Existing keys/history remain available
for audit, and private grant backups allow rollback.

`retire-openclaw-access.yml` removes only the verified old OpenClaw public key
from Daniel's authorized keys on Hetzner and AI Lab. The Hetzner grant was removed
from source; the ComfyUI role now removes the disabled legacy grant. Other keys,
especially the distinct personal Hermes/WanGP key, remain untouched. No runtime,
Node.js installation, personal files or historical data are deleted.

Daniel explicitly authorized permanent removal of the separate legacy `Hausfee`
key. It is declared in `absent_clients` with its verified old team ID. The
reconciler deletes only that exact alias/team match and verifies absence on both
gateways. The current `hermes-multipurpose` client and Pocket ID identity remain
unchanged. To intentionally provision a new client with the old alias, remove its
absence declaration first. No credential backup is created for this deletion.

## Independent login/client namespaces

The subsequent split moved the previous mixed subject/group graph into explicit
`clients`/`client_groups` and `login` sections. Rendered local/remote grants,
retirements, Pocket ID memberships and OAuth owner bindings were byte-identical
before and after. Regression tests explicitly change login membership and client
owner metadata and confirm that bot capabilities do not change.
