# Private Bambu printer and OrcaSlicer

`bambu-printer.yml` owns the AI Lab stack. `setup.yml --tags bambu-printer`
selects the same role. The existing local LiteLLM Docker network must exist first.
`bambu-forward.yml` maintains a restricted SSH forward from home Caddy to the
loopback-only Selkies desktop. `bambu-publish.yml` reconciles only this catalog
site and its two private DNS aliases, preserving the unmerged CAD configuration.
`bambu-local-gateway.yml` inserts only the catalog's Bambu server, retains a private
backup and reloads the existing LiteLLM container without rebuilding its image.

Browser: https://orcaslicer.kirelabs.org (private LAN/Tailnet access).
Pocket ID is the only browser authentication; the existing `admins` group admits Daniel.
Use `orcaslicer-auth.yml` for scoped authentication deployment. The former Basic Auth
password synchronization and browser credential mount are retired.
The printer access code is encrypted in `group_vars/all/bambu_printer_secrets.yml`.
Ansible renders it to a root-only `printer.env`, with logging and diff disabled.
No printer credential is embedded in an image or the LiteLLM catalog.

GUI and MCP use the same digest-pinned OrcaSlicer-derived image, installation and
bundled profiles. Both mount `/opt/bambu-printer/config` as `/config` and
`/opt/bambu-printer/jobs` as `/jobs`. MCP uses the same home/config directory and
runs the same Orca executable under Xvfb. Export explicit GUI custom presets or a
3MF project and select them in the MCP slice call; merely changing the selected
GUI preset does not select it for an independent CLI invocation.

The MCP has no host port. Only the local gateway network reaches Supergateway;
its allowlist excludes direct temperature, motion and printer-settings tools.
Printing and uploads remain available to the existing `home_admin` capability.
A print still requires Daniel's explicit Go; the tool allowlist does not enforce
human approval inside uploaded G-code. No printing or printer mutations are used
for verification.

## Verification on 2026-12-06

MCP 1.1.109 native HTTP initialized once with 200 but returned 500 on a second
initialization. The existing SolidCraft Supergateway 4.3.0 stdio/session pattern
avoids that issue. Multiple fresh sessions and ten allowed tools were verified.

Through the local LiteLLM gateway with the existing Hermes credential:

```json
{"status":"IDLE","connected":true,"temperatures":{"nozzle":{"actual":13.15625,"target":0},"bed":{"actual":10.875,"target":0},"chamber":5}}
```

AMS readback (all four slots loaded):

| Slot | Material | RGBA | Remaining % |
| --- | --- | --- | --- |
| 0 | ABS | 000000FF | 9 |
| 1 | PETG | 00000000 | 24 |
| 2 | PETG | FF911A80 | 100 |
| 3 | PLA | 2D2B28FF | 55 |

A generated 20 mm cube was dry-sliced with an explicit hypothetical 0.4 mm P1S
profile: return_code 0, one plate, no warnings. `/jobs/cube20_sliced.3mf` contains
the result. It was never uploaded or printed. Physical nozzle and plate type
remain unverified. Automatic AMS profile resolution returns `unresolved` for all
slots with Orca's bundled cache; select explicit matching profiles before actual
printing. The successful cube is a software smoke test, not an ABS qualification.

Rollback: remove only the Bambu gateway block and reload the proxy; stop the
`bambu-printer` Compose project and `bambu-forward` service; remove only its
Caddy block and DNS alias files and reload the affected services. Retain config,
jobs, credentials and private backups. Do not restore whole shared config files
over concurrent changes.

Private HTTPS was verified from AI Lab with normal DNS and certificate validation:
anonymous access returned 401, the stored desktop identity returned 200. Both
resolver aliases were deployed. The Caddy/DNS reconciliation repeated with zero
changes; the stack check likewise reported zero changes. Browser WebSocket/video
rendering and access from Daniel's device were not exercised. A separate unrelated
LiteLLM key denial test was not performed.

## Desktop rendering and LAN setup

The desktop uses only the reserved media GPU via the same NVIDIA runtime/DRI
mapping as SolidCraft. The MCP/headless slicer does not receive GPUs. Orca's own
log verified NVIDIA OpenGL on the RTX 5060 Ti; Selkies verified NVENC H.264 and
DRI3 zero-copy capture. EGL remains Mesa software under this X11 stack; do not
claim every WebKit surface is GPU accelerated. There is no container CPU quota.

The Bambu networking plugin is required by the GUI even for LAN-only operation;
it is separate from the MCP's own MQTT/FTPS implementation. The role installs a
checksum-pinned compatible plugin and seeds only the configured printer's local
binding, preserving other app settings and a private initial backup. This avoids
depending on multicast discovery across Docker bridges. Printer credentials stay
in the existing encrypted variable and private runtime config. No host networking
or printer-side settings changes are required.

Noto Sans, Noto Mono and Noto Color Emoji were already installed, as on SolidCraft.
The inherited 192 DPI produced oversized/clipped wx controls. The desktop now
uses 96 DPI, unit GTK scale, antialiasing and slight hinting. Grayscale glyphs avoid
subpixel color fringes in H.264 4:2:0. Selkies uses native client resolution rather
than CSS stretching, with a higher-quality CRF and still-frame refinement. The
installed Selkies CLI offers no 4:4:4 selector. Existing client-side stream options
may override defaults; reset those options if an old browser session retains them.

For desktop-only maintenance, use `bambu-printer.yml -e
'{"bambu_printer_services":["slicer"]}'`. During the font change, the MCP container
ID and start timestamp were verified unchanged. AMS diagnosis was explicitly
cancelled; no concurrent-client test or MCP stop was performed for it.
