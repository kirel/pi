# T3 Code runtime

This role builds and runs T3 Code on AI Lab. Versions, image settings, user,
ports and host paths are owned by [defaults/main.yml](defaults/main.yml), with
fleet overrides in [AI Lab variables](../../group_vars/ailab_ubuntus.yml).
The URL belongs to `services.t3-code-ailab` in the
[service catalog](../../group_vars/all/services.yml).

```bash
uv run ansible-playbook setup.yml --tags t3-code --limit ailab_ubuntus
```

The deployment builds the image from [Dockerfile.j2](templates/Dockerfile.j2).
For monitoring-label-only updates, use the `autokuma-labels` tag instead;
see [AutoKuma](../../docs/autokuma.md).

## Persistence and prerequisites

[tasks/main.yml](tasks/main.yml) is the authoritative container definition:

- `t3_code_data_dir` is mounted at `/data` and used as `T3CODE_HOME`.
- Daniel's host home is mounted read-write at the same home path in the
  container. Workspaces, Codex credentials and SSH files are therefore shared
  with the host, not isolated copies. Preserve this state during updates.
- The role creates workspace and credential directories but requires the SSH
  directory to exist. Directory creation does not provision credentials.
- The process runs as `t3_code_user`; host directory ownership must match.

After changes, verify container startup, access through the catalog URL and
an actual project/thread operation. A running container or HTTP response alone
does not establish provider authentication or workspace access.

For the independent LiteLLM MCP integration and remote gateway reconciliation,
use [T3 MCP through LiteLLM](../../docs/t3-mcp-litellm.md).

## Provider updates

Resolve the configured provider executable in T3 before updating it. A CLI
found on the shell PATH need not be the runtime T3 uses.

- Codex's image-installed package is pinned by `t3_code_codex_version`.
  Keep that pin consistent with runtime upgrades so a rebuild preserves them.
- Claude Code can use the native installation in the shared home directory.
  Verify T3's configured path before using its native updater.
- Antigravity with an empty `binaryPath` uses T3's managed installation under
  `/data/tools/antigravity-acp/`, independently of `~/.local/bin/agy`.
  Use T3's provider installation/update flow. Do not run `agy update` inside
  a managed version directory, change its permissions, or overwrite its binary.
  These directories are intentionally immutable; T3 installs a new version
  and switches `active.json`, preserving running processes.

For headless Antigravity maintenance, the verified RPC contract uses
`provider.install.start` with `{"instanceId":"antigravity"}`, followed by
`provider.install.subscribe` until `phase: succeeded` or a failure. The generic
`server.updateProvider` method is not supported for this managed installation.
Recheck the live contract after T3 upgrades. Use scoped, short-lived credentials
without printing them; installation requires `providers:manage`.

Verify the terminal installation result and run `--version` on the executable
selected by `active.json`. Shell `agy --version` alone is insufficient. Keep
the persistent `/data` mount and T3's ownership of its version directories;
provider-only updates do not require recreating the container. A version check
does not prove a new authenticated model session works.

## Codex sandbox profiles

Docker's default Seccomp and AppArmor profiles block nested Bubblewrap namespaces
and mounts. The role installs dedicated profiles in `files/`, based on Moby's
Apache-2.0 profiles. Seccomp additionally permits clone, unshare, setns, mount,
umount2 and pivot_root; AppArmor permits mount and pivot_root. The container
retains its non-root user and default capability set. The AppArmor profile uses
ABI 4 and explicitly permits unprivileged user namespaces for both Bubblewrap
and Chrome. No host sysctl is changed.
These exceptions broaden the container boundary to let Codex enforce its inner
sandbox; they do not select full-access for threads.

Deploy only profiles and container configuration without rebuilding the image:
`uv run ansible-playbook setup.yml --tags t3-code-sandbox --limit ailab_ubuntus`.
This recreates T3 Code, so finish other active turns first. Check a real
`codex sandbox -- /bin/sh ...` command, including denial of writes to an otherwise
user-writable path outside the workspace. Profile updates should retain Moby's
unrelated restrictions.

## T3 Connect tunnel

The Cloudflare tunnel transport is owned by
`t3_code_tunnel_transport_protocol` in `defaults/main.yml` and passed to
cloudflared through `TUNNEL_TRANSPORT_PROTOCOL`. The home uplink times out on
QUIC handshakes, so the role uses HTTP/2 over outbound TCP port 7844. Normal
HTTPS connectivity alone does not verify this tunnel port.

Apply transport-only changes with `t3-code-sandbox` to update the container
without rebuilding the image. This briefly restarts T3; existing `/data` state
and the T3 Connect login/link are preserved. Verify `docker exec t3-code t3
connect status` reports reachable, rather than merely checking the ordinary
Caddy URL. Do not log out or replace stored credentials to fix transport errors.

## Integrated browser

The image installs Chrome Headless Shell's shared libraries and system fonts.
T3 downloads its matching browser into the persistent `/data/tools` directory
on first use. Keep this directory across upgrades.

The enforced host `t3-code-sandbox` profile permits Chrome's user namespaces;
the image also contains a copy at `/etc/apparmor.d/t3-chrome-headless-shell`
so T3's host-setup detection recognizes the container setup. This copy is not a
separately loaded or unconfined host profile. Chrome still runs as the ordinary
container user with its sandbox enabled. Do not set
`T3CODE_SERVER_BROWSER_SANDBOX=0` or add `--no-sandbox`.

Browser-library/image changes require the full `t3-code` deployment, not just
`t3-code-sandbox`. Verify a real sandboxed browser launch and a page render;
HTTP availability of the T3 UI alone does not verify the browser.

## Pi LiteLLM context limits

Both T3 runtime definitions set `LITELLM_TRUST_PROXY_LIMITS=1` so Pi's
LiteLLM extension uses the gateway's model limits instead of capping them at an
older built-in catalog value. Model identity and CPA-specific overrides remain
in `group_vars/all/llms.yml`; see the Pi role's metadata deployment guide.
Environment changes require recreating the Docker service or restarting the
native service. Finish active turns first, then refresh Pi's model discovery.
