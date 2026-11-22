# Tessera remote builds

`tessera-build.yml` owns an isolated ESPHome headless build receiver on AI-Lab.
It creates only its Compose project under `/opt/tessera-build`, with a dedicated
Tailscale sidecar, persistent identity/configuration/cache/build directories,
and no host-published ports, GPU mounts, HTTP dashboard, route advertisements,
DNS changes or HA restart. Image pins and limits belong in that playbook.

The receiver binds TCP 6055 to its own Tailnet address. Tessera on the NUC is
the allowed first-pair source. Noise authenticates the paired peer; Tailscale
provides the private transport. Both projects retain their identities across
container recreation. ESPHome and Tessera explicitly consider operation over
VPNs/Tailscale best effort, outside their supported same-LAN deployment.

Deploy only this project:

```sh
uv run ansible-playbook tessera-build.yml --limit ailab-ubuntu
python3 scripts/tessera_build_pair.py
```

The pairing helper privately reads the one-time key and computes the receiver's
public-key fingerprint over existing SSH access. It compares the fingerprint
with Tessera's native preview before pairing and reads back the live state.
It refuses to replace a different configured build server. Do not print the
receiver's unfiltered bootstrap logs or either project's identity/secret files.

`scripts/tessera_build_verify.py --start` explicitly queues one **build-only**
job for the existing garage profile. It never requests install, upload, update
or flashing. Without `--start`, it only reads that job's status and returned
firmware hashes. Its marker under Tessera's `/data` prevents accidental duplicate
submission. Existing builds keep their queue position and are never cancelled.

```sh
python3 scripts/tessera_build_verify.py
python3 scripts/tessera_verify.py
```

Before the first test, the existing ESPHome directory was backed up privately
to `/opt/tessera/esphome.before-ailab-build.tar.gz` on the NUC. A pre-existing
build-server configuration, if present, was preserved beside it under
`/opt/tessera/data/build-server.before-ailab.json`. These are private recovery
files, not handover artifacts. Native Tessera builds can refresh the profile's
managed package/language fields; the verifier reports whether the profile hash
changed. Never restore a whole directory over subsequent user changes.

Rollback: turn off **Settings → Build server → Build screens on this server**
in Tessera (or forget that server). Stop/remove only the dedicated project:

```sh
ssh daniel@192.168.50.10 \
  'cd /opt/tessera-build && sudo docker compose -p tessera-build -f compose.yaml -f build.yaml down'
```

This retains all persistent data and identities and leaves the Tailnet node
offline. Do not remove the data or Tailnet registration unless separately
requested. Recreating the Tailscale sidecar changes its network namespace;
recreate only the receiver as well when deliberately upgrading that sidecar.

## Skill handover

`docs/tessera-skill/esp-screens.zip` was fetched through the authenticated exact
endpoint `https://homeassistant.kirelabs.org/api/ingress/tessera/api/claude-skill.zip`.
The archive contains only `esp-screens/SKILL.md`. Its bytes were compared to the
running app's static `claude_skill.archive()` generator: no private installation
details or credentials are included. `docs/tessera-skill/SKILL.md` is its exact
extracted source, stored here only for handover; it is not an installed skill
and grants no authority. The parent handles any skill installation separately.

Sources: [Tessera builds](https://github.com/MaxGramser/homeassistant_espscreen/blob/main/docs/BUILDS.md),
[Device Builder](https://github.com/esphome/device-builder),
[headless startup](https://github.com/esphome/device-builder/blob/main/esphome_device_builder/_remote_build_only.py).
