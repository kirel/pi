# Frigate: staged single-doorbell deployment

Independent of the HA Compose project. `frigate.yml` is intentionally not included
in `setup.yml`; defaults refuse activation. Deployment requires explicit activation and connected hardware.

## Before deployment

Connect Coral to the NUC. Provide `frigate_enabled: true`, `frigate_camera_host`,
`frigate_camera_user`, and `frigate_camera_password_ref` in host variables.
The password reference uses `op://homelab/...`; AI Lab resolves only that field and sends
the rendered configuration directly to the NUC over SSH. No resolved credentials
return to the controller.
Use the existing secure handover for credentials; never put plaintext in Git.
The main/sub inputs use RTSP. This camera redirects HTTP to HTTPS with a local
certificate, so the initial HTTP-FLV setup was replaced. The local camera user
may differ from the Reolink cloud account username.
Confirm actual resolution/codec, audio and bitrate before accepting retention.
Native HA Reolink integration remains responsible for the bell and controls.

Run `uv run ansible-playbook frigate.yml --syntax-check`, then, only when deployment
is authorized, `uv run ansible-playbook frigate.yml`. Hardware checks precede
mutations. No CPU detection fallback is configured. UI uses https://frigate.kirelabs.org through Caddy, with Frigate authentication.
The authenticated HTTP backend binds only to localhost; Caddy owns TLS.
`services.yml` owns the URL and static Homepage entry. Deploy Caddy and Pi-hole
after catalog changes, and homepage-config after changing its entry.
No unauthenticated 5000, restream or go2rtc API is exposed.

## Storage and operation

Defaults own paths, quota and image pin. Media goes in a separate dataset outside
Sanoid's existing non-recursive dataset list. Do not add it to snapshot or Borg
policies: retained snapshots would defeat rolling deletion. The role never imports
or modifies the old Frigate DB/media. Config/SQLite/cache remain local on ext4.
Cache is disk-backed because host memory is constrained; it is not an offline queue.
Exports are not removed by recording retention; monitor their size separately.
Quota exhaustion can stop new recordings even when the pool still has space.
Alert on dataset/pool free space and stale recording segments before production.

The existing `/home/nuc/config` Borg source includes the new state. A raw copy of
live SQLite is not a verified restore: before upgrades stop this container and
back up config and DB together, excluding cache. Test restoration before treating
that backup as protection.

Docker uses `unless-stopped` so Frigate can return after a daemon or host restart.
An explicit manual stop keeps it stopped. The playbook verifies the media dataset
before deployment; Docker automatic restarts do not repeat that identity check.
Boot ordering and missing-dataset behavior have not been validated. A dedicated
mount dependency and per-start filesystem identity guard remain outstanding.

## Acceptance and rollback

Validate Coral inference, VAAPI decoding, real person events, day/night playback,
audio, exports and the three-day continuous/seven-day event retention. Measure
actual bitrate and RAM/swap/CPU under simultaneous HA, LiteLLM and Jellyfin use
for at least one day. Recalculate quota/retention from those measurements.
200 GiB is provisional, not a guarantee of seven days of footage.

Rollback: stop the standalone Frigate service; preserve its dataset and state.
HA and old Frigate files remain untouched. For an image upgrade rollback restore
matching config/DB and the previous image together. No destructive cleanup is
part of the role. The old HA template is retained as historical reference but
HA tasks no longer render it or manage Frigate directories.

USB uses a bind mount plus the USB character-device cgroup rule because Coral
re-enumerates after firmware loading. The dedicated Docker subnet avoids the
NUC Tailscale route for 192.168.0.0/24; do not revert to automatic IPAM.
