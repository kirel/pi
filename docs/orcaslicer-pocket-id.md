# OrcaSlicer Pocket ID pilot

The existing Pocket ID and OAuth2 Proxy roles protect the OrcaSlicer browser
front door. The service catalog owns the client, callback and proxy port;
`access_policy.login.service_groups.default` selects `admins`. Live membership
was verified to contain Daniel only. The existing host-only secure proxy cookie
covers requests and WebSocket upgrades on the OrcaSlicer hostname. OAuth2 Proxy's
installed `proxy-websockets` default is true.

Apply from the repository root:

```sh
uv run ansible-playbook orcaslicer-auth.yml
```

The pilot retains desktop Basic Auth and its existing homelab 1Password item.
After Pocket ID login, the browser may therefore still request the desktop
credential. Do not remove it or migrate FreeCAD/SolidCraft until Daniel accepts
login, moving video, mouse and keyboard interaction, and reconnect after reload.
No authenticated WebSocket/video or TURN path is claimed as verified.

Return the front door to its previous Basic Auth route:

```sh
uv run ansible-playbook orcaslicer-auth.yml -e '{"orcaslicer_oidc_enabled":false}'
```

This runtime rollback leaves the OIDC client/proxy and its secrets available;
a subsequent ordinary pilot apply enables OIDC again. To keep rollback as the
repository default, also set the owning variable in `group_vars/all/pocket_id.yml`
to false. No credential is transferred through chat or a host file path.

The playbook registers clients without restarting Pocket ID, maintains only the
Orca proxy, renders the owning Caddy template, replaces exactly the Orca site in
the live configuration, validates it and reloads Caddy. Other live routes remain
byte-identical. This scoped deployment is necessary while the full Caddy plan
contains unrelated drift (including a currently absent Jitsi route). Secrets and
Caddy backups remain private; candidate contents are never logged.

## Verification on 2026-12-06

- CAD worktree merged onto master, conflicts preserved Bambu/Orca and CAD entries;
  desktop and SSH-forward check/diff runs returned no changes on both hosts.
- Full Caddy check was not a byte-level no-op: site order/format, Orca logging and
  the absent Jitsi route differ. Full Pi-hole check also proposed unrelated changes;
  only CAD DNS was applied, with zero changes on both resolvers.
- Anonymous Orca HTTP and WebSocket-upgrade requests returned 302 to Pocket ID;
  direct proxy Upgrade probe also returned 302, not 400. This is not a 101 test.
- OIDC callback is `https://orcaslicer.kirelabs.org/oauth2/callback`, with PKCE and
  group restriction. The shared browser displayed “Sign in to OrcaSlicer”.
- Rollback returned 401, then reapply restored 302. Other Caddy blocks were
  byte-identical across all three changes; CAD browser/MCP anonymous calls still
  returned 401 from the AI Lab source. No CAD or Bambu backend was restarted.
- Shared browser was healthy: `preview_status` with no tab reported unavailable;
  `preview_open` created a working tab. No service repair was needed. Preview has
  no Basic-auth credential input, so authenticated rendering/interactivity remains
  unverified. Daniel must complete the passkey and streaming test.
- Six targeted tests passed. Full unittest discovery ran 104 tests with two
  pre-existing recipe-access expectation failures and missing `aiohttp` for one
  module. The first proxy check-mode bootstrap also stopped at its not-yet-created
  cookie key; the real apply created it normally.
