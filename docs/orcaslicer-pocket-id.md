# Streamed desktop authentication

OrcaSlicer, SolidCraft and FreeCAD use the existing Pocket ID and OAuth2 Proxy
roles as their only browser authentication. Each service has a host-only secure
cookie, an exact `/oauth2/callback` registration, PKCE and the `admins` restriction.
The service catalog owns these values. Daniel is the sole current admins member.
Backend Basic Auth and its credential mounts are removed; the desktop HTTP ports
remain loopback-only. CAD `/mcp` routes retain their source-IP and bearer checks.

```sh
uv run ansible-playbook streamed-desktops-auth.yml
# Only OrcaSlicer:
uv run ansible-playbook orcaslicer-auth.yml
```

The playbook configures each proxy before removing backend Basic Auth. It renders
the owning Caddy template, replaces only the selected site blocks, validates and
reloads Caddy without restarting it. This preserves unrelated live configuration
drift. The desktop containers must be recreated when environment changes; CAD MCP
companions share their network namespace and must follow. Profiles and projects
remain mounted. Finish editing/save documents before a future recreation.
`bambu-publish.yml` also uses this authenticated deployment path.

Do not use the former `orcaslicer_oidc_enabled=false` rollback: Basic Auth is now
retired, so a direct browser route would be unauthenticated. Recovery must keep
the proxy gate or first reintroduce a backend authentication mechanism. Private
configuration backups remain available, but are not an automatic safe rollback.

## Verification on 2026-12-06

Daniel accepted OrcaSlicer's passkey login and stream before Basic Auth removal.
All three public desktop URLs then returned 302 to Pocket ID and displayed their
application sign-in page in the shared browser. Direct loopback desktop requests
returned 200 after recreation, without credentials. Each OIDC client retained the
correct callback and restricted `admins` group. OAuth2 Proxy enables WebSocket
proxying by default; anonymous Upgrade requests return redirects, not 400.

Both CAD MCP endpoints completed authenticated read-only `initialize` with HTTP
200 and a serverInfo result. Anonymous requests returned 401 from AI Lab and 403
from the NUC, as before. FreeCAD briefly returned 502 during initial startup and
then recovered; its container namespace matches the recreated desktop.

The Orca browser password synchronization code, default reference, credential
mount and runtime files were removed. The unused homelab 1Password item was
archived after checking active container references; printer/MCP credentials were
not changed. CAD's historical browser files are retained but no longer mounted.

Daniel must still accept SolidCraft and FreeCAD passkey login, video, mouse and
keyboard input, and reconnect after reload. These authenticated browser paths
cannot be tested with his passkey by the agent. The shared browser itself is
healthy; `preview_open` creates a tab when `preview_status` reports none.
