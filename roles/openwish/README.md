# OpenWish

The catalog owns the hostname, split DNS, port and exact guest rules. The NUC
serves the full site privately. Dashserv reuses its separate HTTPS listener,
validates the NUC certificate over Tailscale and forwards only the anti-forgery
and guest cookies. Public forms use ordinary HTML submissions. Keep scripts,
MCP, OAuth and account pages private. When updating the digest, check the
fingerprinted CSS, anti-forgery cookie name, form encoding and SQL fixture
against that build. Re-run the guest test before publication.

Use only setup.yml. Run each step with --check first. The credential
controller must have op-sa, requests and BeautifulSoup. Bootstrap is for a
fresh database only. It restricts first registration to the controller,
provisions the local administrator in 1Password, confirms that one account
without email and closes registration before releasing private access.
Do not enable the normal shared proxy roles on an uninitialized instance.

```sh
uv run ansible-playbook setup.yml --tags openwish --limit homelab
uv run ansible-playbook setup.yml --tags openwish-dns --limit nameserver,homelab
uv run ansible-playbook setup.yml --tags openwish --limit homelab -e openwish_phase=bootstrap
uv run ansible-playbook setup.yml --tags openwish-edge --limit dashserv -e openwish_phase=edge
```

For verification use a controller outside the Tailnet with public internet
access and private LAN access to Ansible targets. Set PROBE to an absolute
scratch directory. Use a sandbox-capable Chromium host. Verification creates a
random temporary test list, checks real guest forms, revokes it and removes the
fixture. The default probe also checks public DNS over HTTPS. Confirm private
paths including /Account/Login, /admin and /mcp return 404 on the public IP.
Stop and withdraw the edge if guest verification fails.

```sh
uv venv "$PROBE/.venv"
uv pip install --python "$PROBE/.venv/bin/python" playwright
PLAYWRIGHT_BROWSERS_PATH="$PROBE/browsers" "$PROBE/.venv/bin/playwright" install chromium --only-shell
uv run ansible-playbook setup.yml --tags openwish --limit homelab -e openwish_phase=verify -e probe_root="$PROBE" -e openwish_probe=override
uv run ansible-playbook setup.yml --tags openwish --limit homelab -e openwish_phase=public-dns
uv run ansible-playbook setup.yml --tags openwish --limit homelab -e openwish_phase=verify -e probe_root="$PROBE"
```

The hourly openwish-backup timer writes an atomic PostgreSQL custom dump
under the protected config directory alongside the environment and key ring.
Borg includes that directory. Restore those files together and restore the
dump into an empty compatible database before starting the web service.
The live PostgreSQL volume lives separately. A successful dump alone does
not verify an archive or restore.

## Rollback

Close public access first, then withdraw its exact A record. These actions
leave the private service running. Revert the corresponding catalog declarations
before future general reconciliation to prevent republication.

```sh
uv run ansible-playbook setup.yml --tags openwish-edge --limit dashserv -e openwish_phase=edge -e openwish_remove=true
uv run ansible-playbook setup.yml --tags openwish --limit homelab -e openwish_phase=public-dns -e openwish_remove=true
```

For a complete withdrawal also remove the private site and DNS entry and stop
the dedicated containers and dump timer. Keep all persistent data and the
vault item. Run these steps before reverting the role.

```sh
uv run ansible-playbook setup.yml --tags openwish --limit homelab -e openwish_phase=private -e openwish_remove=true
uv run ansible-playbook setup.yml --tags openwish-dns --limit nameserver,homelab -e openwish_remove=true
uv run ansible-playbook setup.yml --tags openwish --limit homelab -e openwish_phase=stop
```
