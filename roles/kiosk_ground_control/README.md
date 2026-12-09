# Ground Control on the NUC

Standalone deployment: `uv run ansible-playbook kiosk-ground-control.yml`.
The role owns its digest-pinned official CPU image and `/opt/kiosk-ground-control`.
It does not publish DNS, proxy routes or mDNS. The listener binds only the NUC LAN
address; hosts with routed access to that LAN can also reach it. No firewall rules
are added. HA authentication protects management; `/` and `/health` are public.

## Manual private setup

1. On the trusted home LAN open http://192.168.50.5:10900 and choose **Log in
   with Home Assistant**. Use the existing HA account via the configured HTTPS HA
   URL. No service-wide HA credential is provisioned.
2. On one compatible Kiosk Satellite tablet, manually set **Settings > Ground
   Control > Address** to `192.168.50.5:10900`. Ground Control 2026.11.15 should be
   paired with its corresponding Kiosk Satellite release; tablet compatibility
   and installed version have not been checked. This does not configure Fully.
3. In Ground Control's **Kiosks** page approve only that tablet. Leave Vision
   Match/camera and Isolation off. No tablet has been paired by this deployment.
4. On **People**, add the intended person and follow voice enrollment using that
   tablet, enabling enrollment on the tablet only as needed. No person has been
   enrolled by this deployment. Enable the desired Voice Match functions manually.
5. Check Settings still shows Light, session audio retention off, Isolation off.
   UI settings persist and override environment defaults.

Browser HA tokens are stored in localStorage. The Ground Control connection is
HTTP on the trusted LAN, so tokens/audio are not encrypted in transit on this
leg; do not expose it to an untrusted network. The private data directory contains
sensitive voiceprints and enrollment data; disabling session audio retention does
not erase enrollment data or session metadata. Protect backups accordingly.
No camera device is passed through; no kiosk is connected to send camera frames.

## Verification on 2026-11-26

Official image version 2026.11.15 loaded its Light model on the J5005 without AVX;
ONNX Runtime 1.32.0 imported successfully. This proves startup, not real microphone
recognition performance. LAN health from AI Lab returned ok; root returned 200,
unauthenticated `/api/status` and `/api/settings` returned 401, and HA `/api/`
returned 401 anonymously. Effective config: light, keep_audio false, isolator
false, auth homeassistant, mdns false. All 57 preexisting container IDs/start times
were unchanged. No authenticated browser login, enrollment or audio path tested.
Private deployment/probe logs are retained at `/root/ground-control-check` on NUC.

Rollback: stop/remove only `ground-control` in this Compose project; retain the
private data directory. Never use a global Docker cleanup command.

Upstream: https://github.com/jxlarrea/kiosk-satellite-ground-control
Installation: https://github.com/jxlarrea/kiosk-satellite-ground-control/blob/main/docs/installation.md

## Private HTTPS proxy

`services.ground-control` in `group_vars/all/services.yml` owns
https://ground-control.kirelabs.org. Caddy's existing `internal_only` matcher
allows RFC1918, Tailnet and loopback source addresses and aborts other clients;
this is source-IP filtering, not a separate public application route. Requests
forwarded through a trusted internal intermediary inherit that intermediary's
network access. The backend uses the NUC LAN IP because its port is not bound to
loopback. No HA callback or authentication configuration is changed.

The private direct route remains http://192.168.50.5:10900. Official tablet docs
only specify `host:port`, not HTTPS/WSS address syntax, so keep the tablet address
`192.168.50.5:10900` until TLS support is verified separately. The HTTPS hostname
is for browser access. Real HA login/callback is not yet tested.

The initial scoped proxy rollout appended only the service block rendered by the
owning Caddy template to the live file after proving disk/runtime equivalence.
Pi-hole's existing Compose hash was verified, then only its CNAME environment
list was extended; the existing image ID was retained. Caddy was reloaded and
only Pi-hole was recreated. Private rollback/config evidence is in
`/root/ground-control-check` on NUC. The offline DNS replica at 192.168.50.4 was
not changed; it needs reconciliation when reachable.

HTTPS rollout verification: internal DNS returns the expected CNAME and
192.168.50.5. Caddy recovered automatically after initial Regfish API DNS timeout
and ACME secondary-validation NXDOMAIN failures. The follow-up verified normal
DNS and certificate-validated HTTPS from AI Lab: `/health` returned
`{"ok":true,"version":"2026.11.15"}` and anonymous `/api/settings` returned 401.
The served Let's Encrypt certificate explicitly covers ground-control.kirelabs.org
and expires 2027-02-24. No extra retry, reload or configuration change was needed.
All three authoritative nameservers now return NXDOMAIN for the cleaned-up ACME
TXT name, with SOA negative TTL 86400. This is consistent with post-validation
cleanup; it does not prove whether propagation or negative caching caused the
earlier transient failures. Public isolation is verified from the active
source-IP matcher configuration only, not a request from a public client.
