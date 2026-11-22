# Hermes v0.23.0 rollout — 2026-11-06

Status: all seven gateways upgraded and all seven Webapps functionally verified.
Family credential blocker resolved; security incident/follow-up recorded below.
Scope: five Hetzner Docker agents, AI Lab Local, Daniel's bare-metal Hermes.
No Bot Screen packages/images, no core patches, no commits or pushes.
Existing dirty work is preserved. Stable release verified through GitHub:
`v0.23.0`, not draft/prerelease, published 2026-11-05; upstream `2bd378ed1b8d`.

| Instance | Observed version | Native Webapp URL | Authentication / health |
| --- | --- | --- | --- |
| multipurpose | v0.23.0 | https://webapp.multipurpose.kirelabs.org | native login, protected APIs and WebSocket verified |
| marian | v0.23.0 | https://webapp.marian.kirelabs.org | native login, protected APIs and WebSocket verified |
| nele | v0.23.0 | https://webapp.nele.kirelabs.org | native login, protected APIs and WebSocket verified |
| anna | v0.23.0 | https://webapp.anna.kirelabs.org | native login, protected APIs and WebSocket verified |
| sabine | v0.23.0 | https://webapp.sabine.kirelabs.org | native login, protected APIs and WebSocket verified |
| local | v0.23.0 | https://hermes-local-webapp.kirelabs.org | anonymous API 401, wrong password 401, stored dashboard login 200, protected auth/session/status APIs 200; gateway running; real WebSocket `session.list` succeeds |
| Daniel bare metal | v0.23.0 | https://webapp.hermes.kirelabs.org | anonymous API 401, wrong password 401, stored dashboard login 200, protected auth/session/status APIs 200; gateway running; WebSocket `session.list` succeeds |

## Changes and persistence

Docker pins use the official slim `nousresearch/hermes-agent:v0.23.0` beneath the
existing thin supervisor image. The upstream image includes the native Webapp
bundle. Native Webapp runs on the existing gateway, not a second scheduler.
Local's container listener is published only at host `127.0.0.1:18081`; its
existing private Caddy serves HTTPS. Dashboard routes remain intact.

Bare-metal source update completed successfully with deferred gateway restart.
An attempted native Webapp source build exceeded the VPS's available memory and
was OOM-killed. The exact official v0.23.0 image's prebuilt Webapp bundle was
copied into the source install instead. Upstream's `source_product_current`
returns true; index exists and bundle is not marked stale. No core edits,
desktop image or desktop packages were needed. The failed transient build unit
is no longer running.

All six Docker agents passed private before/after comparisons for model,
providers, fallbacks, MCP servers, image defaults, terminal, skills, session reset,
cron configuration and `.env` (only boolean results emitted). Persistent mounts,
shared workspaces and safe roots are unchanged by this rollout.

Local dashboard and Webapp genuinely share the native password provider. Existing
username/password from `homelab/3ymlgblgjyqx4voyepqzvisnp4` authenticate both.
No password rotation is required. Local's item now contains a labelled Webapp URL
and additional URL; exact readback comparisons confirm all original fields,
username and password are unchanged and the URL is correct. Bare-metal item:
`homelab/2qxrrenjodqewqxetuc54yvfry`: the same URL/field preservation and exact
credential comparisons passed. Both native surfaces share its existing login.
Existing dashboards remain working at https://hermes-local.kirelabs.org and
https://hermes-baremetal.kirelabs.org.

Bare-metal publication uses `hermes-service publish webapp 9120`. The owning
wildcard Caddy template now binds to the Tailnet IP, matching the existing
dashboard listener; without this, that listener answered the wildcard hostname
with an empty 200. Config validation and reload passed. Native listener is only
`127.0.0.1:9120`; the VPS public IP's port 443 times out from AI Lab. Existing
UFW Tailnet restrictions are unchanged.

## Backups and rollback

On both hosts: `/var/backups/hermes-v023-20261106/` (root-private), containing
previous Compose file, previous image ID, data archive, separate consistent
SQLite backups and private configuration comparison baselines. Old derived image
retained as `hermes-agent-supervisor:rollback-v0226-20261106`.
Hetzner archive covers all five data directories and supervisor definitions;
AI Lab archive covers Local. Tar archives were taken live; separate SQLite
backups are authoritative for database restoration.

Bare-metal additionally retains its updater backup
`/home/daniel/.hermes/backups/pre-update-2026-11-06-113334.zip` and private
`/home/daniel/.hermes/backups/v023-20261106/` (previous source commit, venv,
config, environment, update log/exit). Explicit state.db backup is under the
root-private backup directory because the updater's quick snapshot skips its
2 GiB database. The independent backup passed SQLite `PRAGMA integrity_check`:
`ok` before any gateway restart.
Previous bare-metal version: v0.22.6 (`f0d94882`); previous Docker base:
`nousresearch/hermes-agent:v0.22.6`. No stop timeout was recorded for the
controlled bare-metal restart. No session IDs were lost.

Docker rollback: stop only affected `hermes-*` services, restore the saved
Compose/image selection and affected persistent data when necessary, replace
state.db from its consistent backup with services stopped, then start those
services with `docker compose --pull never --no-build --no-deps`.
Never restore a database over a running gateway.

## Commands and checks

- `uv run ansible-playbook setup.yml --tags hermes-tools --limit ubuntu-8gb-fsn1-1`
- `uv run ansible-playbook setup.yml --tags hermes-tools,hermes-config --limit ailab-ubuntu`
- `uv run ansible-playbook hermes-dashboard-ingress.yml --limit ailab-ubuntu`
- Caddy and Pi-hole check/apply limited to homelab; Pi-hole apply used
  `-e pihole_pull_policy=never`. Backup Pi is unreachable (`No route to host`),
  so its configuration was not changed. Current resolver membership excludes it.
- Bare-metal update runs independently as user service `hermes-v023-upgrade`:
  `hermes update --backup --channel stable --yes --no-gateway-restart`.
- Native Webapp lifecycle is the existing gateway service; no extra daemon.
- Targeted Docker repeats passed with `changed=0` on Local and Hetzner.
- Bare-metal opt-in Webapp configuration and Caddy route binding repeat passed
  with `changed=0` (`--tags hermes-webapp,hermes-publish-config`). Existing
  `hermes-gateway.service` and `hermes-dashboard.service` are active after the
  independently managed restart; update and activation exit codes are zero.
- All seven running gateway records report v0.23.0, commit
  `2bd378ed1b8d6bf2192cb26e0a55ff3091e6bd19`; all are `running`.
- All seven retain every backed-up session ID and their session counts did not
  shrink. Each Docker container has one gateway; namespace-aware host inspection
  found no duplicate home gateways. Bare-metal configuration and existing
  environment values also compare unchanged against the private baseline.
- All six Docker agents: exact v0.23.0, model catalog 200, configured model
  listed, real model request 200 with expected smoke response; all declared
  LiteLLM MCP connections initialize and return nonempty tool catalogs.
- Direct personal MCP exceptions: Marian ClickUp initialize 401; Sabine Craft
  and bare-metal Craft initialize 403. Their configuration/credentials were preserved. No OAuth
  reauthorization or speculative MCP rewrites performed; these downstream
  authentication paths are not claimed healthy.
- All six Docker agents have no Xvnc/Xfce packages, desktop auto-start is false,
  and no removed legacy `browser_*` names occur in their configuration.
- Bare metal: model catalog and real model smoke 200; both LiteLLM MCP tool
  catalogs nonempty (130 / 255 tools). Desktop packages absent and auto-start
  false; no legacy browser names in its config.
- Playbook syntax checks, `git diff --check`, and the existing Safe Root unit
  test passed. Local ingress repeat check reports no changes.
- Private credential checks consume 1Password inside AI Lab processes; no
  passwords, hashes, tokens or private configuration are included here.

## Initial blockers and later resolution

Initially, family account/item mappings were missing. Daniel subsequently
authorized five new LOGIN items in `homelab`; final family evidence is below.
Base and included per-agent Caddy routes had no Basic/Forward Auth to replace.
Local and bare-metal WebSocket/session RPC, 1Password URL write/readback,
authenticated HTTPS, runtime/model/MCP checks, desktop exclusion and targeted
idempotence have passed, subject to the direct personal MCP exceptions above.
Before this credential rollout, family login pages reported
`Sign-in unavailable`. This is resolved by the native password provider below.

Changed sources: image pins / Local settings in
`group_vars/{hetzner,ailab_ubuntus}.yml`, Local metadata in
`group_vars/all/services.yml`; Docker defaults and Compose template; bare-metal
defaults, tasks (including new opt-in `tasks/webapp.yml`), Caddy binding template
and reload handler; existing Local ingress Caddy template. Other dirty role
tasks/env/Tailscale files predate this rollout and were preserved.

## Familienabschluss – 06.11.2026

Daniel autorisierte neue LOGIN-Items in **homelab**. Duplikatprüfung: genau ein
Item pro Instanz. Benutzernamen sind die kanonischen Instanznamen; Hausfee nutzt
`multipurpose`. Alle fünf endgültigen Passwörter sind verschieden, jeweils aus
48 Zufallsbytes (`secrets.token_urlsafe(48)`). Dashboard und Webapp teilen pro
Instanz denselben nativen Login. Exakte Rücklesevergleiche von ID, Titel, Vault,
Benutzername, Passwort und beiden URLs bestanden; keine Werte hier abgelegt.

| Benutzer | Item-Titel | Item-ID im Vault homelab |
| --- | --- | --- |
| multipurpose | Hermes Hausfee – Dashboard & Webapp | hv6mtxewh6yvwxpbs56jbbpjmm |
| marian | Hermes Marian – Dashboard & Webapp | 4hzgswrhvox4227rk4yv325moq |
| nele | Hermes Nele – Dashboard & Webapp | sq3wxglwax6fnd4qpzchmuc5a4 |
| anna | Hermes Anna – Dashboard & Webapp | z3dyr4qwe7hcih32qhi2uofecu |
| sabine | Hermes Sabine – Dashboard & Webapp | 2z4ejjcl4weaxmsuqtzvknei7i |

| Instanz | Dashboard | Webapp |
| --- | --- | --- |
| Hausfee | https://dashboard.multipurpose.kirelabs.org | https://webapp.multipurpose.kirelabs.org |
| Marian | https://dashboard.marian.kirelabs.org | https://webapp.marian.kirelabs.org |
| Nele | https://dashboard.nele.kirelabs.org | https://webapp.nele.kirelabs.org |
| Anna | https://dashboard.anna.kirelabs.org | https://webapp.anna.kirelabs.org |
| Sabine | https://dashboard.sabine.kirelabs.org | https://webapp.sabine.kirelabs.org |

Alle zehn Oberflächen bestanden: HTTPS-/HTML-Seite 200; Auth-/Session-APIs
anonym 401; falsches Passwort 401; endgültiger gespeicherter Login 200;
authentifizierte Auth-/Session-/Status-APIs 200; Gateway `running`, v0.23.0.
Alle fünf Webapps bestanden eine echte authentifizierte WebSocket-`session.list`.
`/api/status` ist laut nativem Hermes-Vertrag öffentlich (200), kein geschützter
Session-Endpunkt. Die anonymen Webapp-Antworten enthalten ausschließlich die
vorgesehenen gekürzten Zustands-/Auth-Metadaten; dies wurde separat geprüft.

Dauerhaft: drei native Auth-Env-Felder je Instanz im bestehenden verschlüsselten
`group_vars/all/secrets.yml`; keine neuen laufzeitabhängigen `op://`-Referenzen.
Items können verschoben/geteilt werden, ohne den laufenden Login zu verändern.
Listener und öffentliche URLs stehen in `group_vars/hetzner.yml`. Publikation
über `docker exec --user hermes hermes-<instanz> hermes-service publish webapp 9120`;
Routen bleiben auf den bestehenden persistenten Caddy-Mounts erhalten.
Nur `webapp.nele` benötigte einen zusätzlichen Tailnet-A-Record; gezielter
Regfish-Check/Apply erfolgreich, Wiederholung ohne Änderung.

Apply: `setup.yml --tags hermes-env,hermes-config --limit ubuntu-8gb-fsn1-1`, mit
expliziten fünf Hermes-Services und ausschließlich `dashboard`/`webapp` aus den
deklarierten Overrides. Kein Build/Pull. Wiederholung: `changed=0`.
Env-Render hat `no_log: true` und `diff: false`. Vier bereits vorhandene
Abweichungen bei `API_SERVER_KEY` wurden nach einem ersten Env-Apply auf die
bisher laufenden Werte zurückgeführt und verschlüsselt deklarativ verankert.
Endvergleich: alle vorherigen Env-Werte und übrigen Konfigurationsbereiche
erhalten. Private Rückfallsicherungen: bestehender Backup-Pfad plus
`family-webapp/<instanz>/{config.yaml,.env}`.

Alle fünf: nativer Webapp-Listener ausschließlich 127.0.0.1:9120, gleiche
isolierte Netzwerk-Namensräume wie ihre Caddies, keine Desktop-Pakete,
`auto_start=false`, genau ein Gateway. Alle gesicherten Session-IDs vorhanden;
Sessionanzahl nicht reduziert. Local und Bare Metal wurden nicht geändert oder
neu gestartet (PID-Vergleich bestanden). Safe-Root-Unittest, Syntax- und
Diff-Prüfung bestanden. Keine MCP-Reparatur, kein weiterer Versionswechsel,
kein Commit/Push; fremde Änderungen erhalten.

### Sicherheitsvorfall / verbleibendes Risiko

Eine YAML-Serialisierungs-Ausnahme gab während dieser Arbeit sensible Werte aus
der Familien-Secretmap in eine Tool-Fehlermeldung aus. Die gerade neu erstellten
fünf Login-Passwörter und Sitzungsschlüssel wurden danach vollständig ersetzt;
die endgültigen Werte wurden separat zurückgelesen und erfolgreich getestet.
Bestehende Familien-Telegram-, LiteLLM- und API-Server-Schlüssel waren ebenfalls
betroffen. Sie wurden entsprechend Daniels Erhaltungsvorgabe nicht rotiert und
müssen als offengelegt gelten. Deren gesonderte Rotation bleibt erforderlich;
der funktionale Rollout beseitigt dieses Risiko nicht.
