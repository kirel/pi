# Mealie

`services.mealie` owns the private hostname/backend; this role owns the pinned
image, SQLite bind mount and native OIDC settings. `pocket_id_clients.mealie`
restricts login to family/admins. No forward-auth proxy is used. The mobile web
UI is the default; compatible apps can use individual Mealie API tokens.
Todoist remains the household shopping list. No imports or sync are configured.

## Deployment

```sh
uv run ansible-playbook mealie.yml --limit homelab-nuc --check --diff
uv run ansible-playbook mealie.yml --limit homelab-nuc
uv run ansible-playbook mealie-ingress.yml --check
uv run ansible-playbook mealie-ingress.yml
```

The scoped ingress play adds only this host to the live Caddyfile, validates and
hot-reloads Caddy. It uses the existing DNS-only reconciler to add the CNAME,
retaining the exact Pi-hole image and all other settings. Normal full Caddy and
Pi-hole role deployments derive the same service from the central catalog.
The backup Pi must be reachable to complete the DNS rollout there.

## Authentication and recovery

Use **Pocket ID** on the login page. OIDC creates accounts on first login;
`admins` become administrators, `family` are regular users. Verified email and
PKCE remain enabled. The local recovery account is `recovery-admin@example.com` (username
`recovery-admin`). Bootstrap renames the upstream account in place and replaces
its factory password before ingress. Removing the factory email also clears
Mealie's first-time setup prompt; account ID, ownership and permissions remain intact. Its random password lives
only in the root-readable `recovery-password` file in the service directory,
following Pocket ID's existing host-generated secret pattern. Retrieve it only
through an authorized private secret workflow; do not print it to agent logs.
The bootstrap verifies recovery login and rejects the factory password.

Passkey completion needs the user's browser. The deployment can verify discovery,
the authorization redirect and restrictions, but cannot impersonate a user.
Native-app OIDC may need that app's exact callback registered; API tokens avoid
that dependency. Do not add wildcard callbacks speculatively.

## Data, backup, rollback

The entire service directory lives below `config_root`, already included in the
NUC Borgmatic source. This covers data, uploaded images, Compose and recovery.
No new backup timer is installed. The explicit Compose subnet avoids the
remote Tailnet route that overlaps Docker's automatic 192.168.0.0 pool. For a consistent manual rollback snapshot,
stop only Mealie before copying its complete data directory, then start it again.
A live filesystem backup alone is not proof of SQLite restore consistency.

For initial-deployment rollback: stop only the `mealie` Compose project without
removing its data; remove only the marked Mealie block from Caddy and hot-reload.
The DNS reconciler prints the retained pre-change container and private backup
location. To undo that DNS step, stop/remove the new `pihole`, rename the retained
container to `pihole`, restore its saved `pihole.toml` and start it. This is suitable
only before later DNS changes. Remove only the Mealie catalog/client entries;
keep unrelated changes. The unused OIDC client may remain disabled or be removed
in Pocket ID. Do not roll back whole shared files over subsequent edits.

Sources: [Mealie OIDC](https://mealie.io/documentation/getting-started/authentication/oidc-v2/),
[API tokens](https://mealie.io/documentation/getting-started/api-usage/),
[Ghee developer's Android/iOS auth description](https://www.reddit.com/r/selfhosted/comments/1wi48hv/ghee_an_ios_and_android_companion_app_for/).

## Deployment verification (2026-11-07)

- `uv run ansible-playbook mealie.yml`: repeat run `ok=9 changed=0 failed=0`.
- Scoped ingress check/deploy passed; Caddy hot reload receives the host file on
  stdin because atomic writes replace the inode of its single-file bind mount.
- HTTPS recovery login and an ephemeral API token successfully read the user and
  empty recipe collection. Test tokens were deleted. Anonymous recipe, user and
  admin requests returned 401; factory password authentication was rejected.
- OIDC redirects to Pocket ID with S256, the registered HTTPS callback, and
  openid/email/profile/groups scopes. User passkey consent remains interactive.
- Hetzner resolves the hostname to the NUC LAN IP and reaches HTTPS via Tailscale.
- SQLite integrity check passed; native backup export was created and its ZIP
  passed integrity validation. Full restore and the next Borg archive are untested.
- Existing container IDs, images and start times stayed unchanged except Pi-hole;
  its image stayed identical and only its CNAME environment field changed.
  Caddy configuration outside the Mealie block remained byte-equivalent.
- Nameserver Pi returned `No route to host`; its CNAME is still pending. Once
  reachable, use `uv run ansible-playbook mealie-ingress.yml --limit nameserver`.
- ACME uses the service's explicit resolver, following the existing Frigate
  convention, so certificate issuance does not depend on the offline backup Pi.

## Native AI

`group_vars/all/mealie.yml` owns the native group provider, gateway, model and
restricted Mealie key/team definition. The service credential is encrypted in
`group_vars/all/mealie_secrets.yml` with the existing Ansible Vault password.
No Hermes credential is reused. Mealie stores its provider credential in its
persistent database; keep that directory and its backups private.

```sh
uv run ansible-playbook mealie-ai.yml --check --diff
uv run ansible-playbook mealie-ai.yml
```

This uses the existing `llm_tools/managed_virtual_keys.yml` API workflow with
only the Mealie key/team selected, then reconciles Mealie's native group API.
No container restart or proxy/model catalog change is required. Ordinary Mealie
role deployment also reconciles the native provider. The key allows one model,
LLM routes only and no MCP membership. Negative checks verify management and
other-model requests are denied. API readback omits the saved secret, so an
apply resubmits the vaulted key even when other settings are unchanged.

Use **Create → Import with AI** for pasted recipe text or recipe images; the
same tested provider is selected for default and image operations. Audio is
not configured. The UI may also offer the native AI ingredient parser.

Verified on 2026-11-07: native provider connectivity and bundled-image recognition
passed. A temporary banana/yogurt text recipe produced two ingredients and an
instruction, and was deleted afterward; existing recipe IDs were unchanged.
This exercises Mealie's structured response parsing, not merely model discovery.
Remote LiteLLM spend records for alias `mealie` showed successful calls through
the selected public alias to CPA. The remote router had no fallback routes.
A full user-photo import and audio transcription were not tested.

To roll back AI only, clear this provider's default/image selections in Mealie,
remove this provider and revoke only key alias/team `mealie` on the remote
LiteLLM. Remove its AI declaration before deploying Mealie again. Recipes,
Pocket ID and other services need no changes.

Official version-compatible guide:
[Mealie AI providers](https://mealie.io/documentation/getting-started/installation/ai-providers/).

## Family MCP access through Hermes

The pinned `rldiao/mealie-mcp-server` declaration, package source, tool allowlist
and `recipes` capability live in `roles/llm_tools/defaults/main.yml`. Its owning
site is local. It runs as stdio inside the existing LiteLLM proxy, not as an
unauthenticated HTTP service. The frozen MCP image and the ordinary Dockerfile
both preserve the isolated runtime and filesystem restriction.

```sh
uv run ansible-playbook mealie-mcp.yml --check --diff
uv run ansible-playbook mealie-mcp.yml
```

The scoped migration builds on the retained pre-change gateway image and retains
the previous container plus private config/permission snapshots for rollback.
It upgrades no other service. Future ordinary `llm-tools` deployments also render
the server and preinstall it from the central catalog. The Mealie service token
is encrypted in `group_vars/all/mealie_mcp_secrets.yml`; the non-admin
`hermes-family` Mealie user belongs to the existing Home/Family household and
cannot administer Mealie or invite users. Its bootstrap password and token are
root-readable within the existing backed-up service directory.

The capability is explicitly assigned only to Daniel, Hausfee and Sabine's
existing Hermes keys AND their teams, matching `litellm_family_users`. Pocket ID's `family` group is an
identity group; LiteLLM's `recipes` is a separate capability, not an automatic
OIDC-group synchronization. New family agents must receive the capability and
add `mealie` to their `litellm_local` server-selection header. The play appends
only that header selection and preserves manual Craft and other configuration.
Active Hermes sessions may need `/reload-mcp` to refresh their tool list.

Allowed tools cover recipes, text/URL AI import, organizers, ingredient parsing
and meal planning. Shopping tools stay excluded; Todoist remains authoritative.
Direct file-upload tools are not exposed. The upstream AI importer also accepts
arbitrary server filesystem paths, so a small checked patch rejects non-empty
`image_paths` before reading files. Text and URL imports remain upstream-native.
This is a filesystem-argument restriction, not a general process sandbox. Photos
can be uploaded directly in Mealie; no shared upload directory is provisioned.

For rollback, stop the replacement proxy, restore the relevant private
`before-mealie-*` config snapshot, rename/start its retained prior container,
and restore only the recorded permission changes. Choose the initial snapshot
to remove MCP entirely (later snapshots may already contain Mealie). Revert only
this server's catalog/grants/header additions, preserving subsequent edits.
Do not restore a whole shared file over later unrelated changes.

MCP live verification (2026-11-07): all five family Docker runtimes discovered
27 allowed tools and successfully read recipes using their own restricted keys.
Sabine's runtime additionally created/read/deleted a scratch recipe and imported
then deleted a scratch AI recipe. Server filesystem arguments were rejected.
A temporary key with only the unrelated `web` group could not call the Mealie
recipe tool and was deleted. Repeat deployment reported `changed=0` on both
hosts. Only the local LiteLLM proxy changed container identity; other NUC
containers retained their image, ID and start time.

Ghee login (2026-11-07): the exact native callback `ghee://oauth/callback` is
registered additively in `pocket_id_clients.mealie` and the existing Pocket ID
client. Both native and web authorization requests with PKCE/S256 reach the
regular `/interaction` login page; an unregistered control URI reaches
`/interaction/error`. No client secret rotation, group/PKCE change or service
restart was required. Passkey completion remains an interactive user action.

Family scope correction: the initial Anna/Marian/Nele grants were too broad.
Their `recipes` grants, the shared Docker team grant and their Mealie selection
headers were removed. The authoritative family is Daniel, Sabine and Hausfee
in `group_vars/all/litellm_family.yml`. Other permissions remain unchanged.
