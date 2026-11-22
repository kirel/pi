# Hermes Stable v0.23.1 – Flotten-Rollout 16.11.2026

**Abgeschlossen: 7/7 Instanzen abgenommen. Stand 2026-11-16T14:49:47+00:00.**
GitHub Latest erneut geprüft: [v0.23.1](https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.1),
veröffentlicht 10.11.2026 01:42:15 UTC, draft=false/prerelease=false.
Tag auf exakten Commit `3b421578588243f920886e6fe79a6faa87ea026e` aufgelöst.
Kein Main/Nightly, keine Core-Patches, kein Commit/Push.

| Instanz | Host / Laufzeit | Vorher CLI / Commit | Nachher CLI / laufender Gateway | SQLite-Backups |
| --- | --- | --- | --- | ---: |
| Daniel Bare Metal | Hetzner `100.82.91.51`, `/home/daniel/.hermes/hermes-agent` | 0.23.0 / 2bd378ed | 0.23.1 / 3b421578, running | 62 |
| Local | AI Lab `192.168.50.10`, `hermes-local` | 0.23.0 / 2bd378ed | 0.23.1 / 3b421578, running | 11 |
| Hausfee | Hetzner `hermes-multipurpose` | 0.23.0 / 2bd378ed | 0.23.1 / 3b421578, running | 19 |
| Marian | Hetzner `hermes-marian` | 0.23.0 / 2bd378ed | 0.23.1 / 3b421578, running | 16 |
| Nele | Hetzner `hermes-nele` | 0.23.0 / 2bd378ed | 0.23.1 / 3b421578, running | 9 |
| Anna | Hetzner `hermes-anna` | 0.23.0 / 2bd378ed | 0.23.1 / 3b421578, running | 15 |
| Sabine | Hetzner `hermes-sabine` | 0.23.0 / 2bd378ed | 0.23.1 / 3b421578, running | 7 |

Alle laufenden Gateways melden den **vollen exakten Ziel-SHA**, nicht nur das Versionslabel.
Sechs Docker-Container: RestartCount=0; je Instanz genau ein Gatewayprozess.
Bare Metal: Gateway PID 616193, Dashboard nach gezielter Aktivierung PID 623257,
beide systemd active; genau ein nativer Gatewayprozess (UID-Filter, Docker separat).
Native Abschluss-Unit exit=0; `hermes update --check --channel stable` exit=0,
up_to_date=true, stable=true, pending=false. Bare-Metal-Quellbaum git-clean.

## Tatsächliche Abnahme

Für **alle sieben**, jeweils Dashboard und Webapp:
anonym `/api/auth/me` und `/api/sessions` **401**, falsches Passwort **401**,
vorhandenes gespeichertes Passwort Login **200**, authentifizierte Auth-/Sessions-/Status-API
**200**, Statusversion **0.23.1**, gateway_running=true/gateway_state=running.
HTML und native JS-Datei **200**; Socket-Ticket **200** und echte authentifizierte
WebSocket-Methode `session.list` erfolgreich. Kein bloßer Login-HTML-Test.
1Password nur prozesslokal auf AI Lab konsumiert, keine Werte/Hashes ausgegeben,
keine Credentials rotiert. Alle sieben echten Modelltests:
`model_smoke_exit=0`, `model_response_ok=true` für Antwort `HERMES_UPDATE_OK`.

Alle vor Sicherung vorhandenen Session-IDs sind weiter vorhanden.
Env, Modelle/Provider, MCP-Konfiguration, Mounts/Safe Roots und Session-Policy unverändert
(per privaten Abschnitts-/Env-Vergleichen, keine Hashwerte veröffentlicht).
Native Schema-Migration: `_config_version`; bei Local nur zusätzlich nicht mehr genutzte
`security.tirith_*`-Felder entfernt, separat auf Gleichheit aller übrigen Security-Felder geprüft.
Desktop-Autostart überall false; keine Desktop-Images/-Pakete/Bot-Screen-Aktivierung.

| Instanz | HTTP-MCP tools/list vorher = nachher | Gateway-Registrierungslog nach Update |
| --- | --- | ---: |
| Local | litellm49, litellm_remote21 | 78 |
| Hausfee | litellm49, litellm_local170 | 227 |
| Marian | litellm12, litellm_local9 | 98 |
| Nele | litellm12, litellm_local9 | 29 |
| Anna | litellm12, litellm_local9 | 29 |
| Sabine | litellm45, litellm_local170 | 223 |
| Daniel | litellm130, litellm_local277 | 415 |

**Schon vorher bestehend:** Marian ClickUp initialize401; Sabine und Daniel Craft initialize403.
Unverändert, keine sachfremde MCP-Reparatur. Registrierungs-Gesamtzahlen enthalten weitere
bestehende direkte/stdio-Tools und sind nicht identisch mit einzelnen Gateway-Katalogen.

## Sicherung und Rollback

Auf jeweiligem Host: `/var/backups/hermes-v0231-20261116/<instance>/`, Instanznamen
`local`, `multipurpose`, `marian`, `nele`, `anna`, `sabine`, `baremetal`.
Root-privat: `home.tar.gz`, private Config/Env-Baseline und Laufzeitmetadaten;
`sqlite/` enthält konsistente sqlite3.backup-Snapshots, Zuordnung in `sqlite-manifest.json`.
**Sämtliche oben gezählten DBs integrity_check=ok; jedes Archiv vollständig gzip-CRC-geprüft.**
SQLite-Sidecars/Caches nicht als DB-Backup verwendet. Native aktuelle state.db war vor Update
konsistent gesichert/geprüft. Bare-Metal-Archiv 5.899.873.368 Bytes, inklusive alter Quelle/Laufzeit;
zusätzlich unveränderte ursprüngliche Gateway-/Dashboard-Units und Drop-ins unter `baremetal/units/`.
Natives Erstupdate meldete eine Backup-Warnung; dessen Sicherung war ausdrücklich nicht
Recovery-Grundlage. Die unabhängigen geprüften Sicherungen waren vorher vollständig.

Docker vorher (auf jeweiligem Host als `hermes-agent-supervisor:rollback-v0230-20261116` erhalten):
- Hetzner: `sha256:f4cfb62a17d7f7014508be0f2c1b53e92595f20dc054e9d9594803c4551017b6`
- AI Lab: `sha256:f9243aba9969b674a1ebb0753502e60ac3256c24f4b5bef6e66747b738eb67d9`

Docker nachher (`hermes-agent-supervisor:v0.23.1`, auch `:latest`):
- Hetzner: `sha256:b1c6aeed9ec153f24a5b0105acb9f8b61c2c154d62f93467bcafa31b00bc3df7`
- AI Lab: `sha256:8642eca3adb87dce91c3138da62e59d410c63409bc11dae14a07741392d98190`

Rollback nur betroffenes Docker-Service-Image per temporärem Compose-Override auf Rollback-Tag
setzen und denselben gezielten up-Befehl nutzen. Bare Metal: betroffene User-Units stoppen,
alte Quelle samt installierter Laufzeit aus Archiv in separatem Verzeichnis wiederherstellen,
kontrolliert zurücksetzen und via User-systemd aktivieren. Persistente aktuelle Daten erhalten;
DB-Restore ausschließlich bei nachgewiesener Datenregression, spätere Sitzungen zuvor sichern.
Alte Version vollständig: `2bd378ed1b8d6bf2192cb26e0a55ff3091e6bd19`.

## Ausgeführte Änderung und Kommandos

Nur zwei neue Ansible-Pin-Zeilen dieses Laufs:
`group_vars/hetzner.yml:17`, `group_vars/ailab_ubuntus.yml:68` →
`hermes_docker_base_image: nousresearch/hermes-agent:v0.23.1`.
Alle vorherigen fremden Änderungen, externe dirty Skills-Checkouts, Shared Mounts und Secrets erhalten.
Live nur bestehende Build-Argumente/ARG ersetzt; keine fremden Env-/Config-/Skills-Neurenderungen.
Enges temporäres Ansible-Play auf zwei Hosts, keine breite Rollen-Ausführung.

```sh
docker build --pull --build-arg HERMES_BASE_IMAGE=nousresearch/hermes-agent:v0.23.1 -t hermes-agent-supervisor:v0.23.1 /opt/hermes-agents/hermes-image
sudo docker compose -p hermes-agents -f /opt/hermes-agents/docker-compose.yml up -d --no-deps --no-build --pull never hermes-<name>
hermes update --backup --channel stable --no-gateway-restart
hermes update --channel stable --no-gateway-restart
systemctl --user restart hermes-dashboard.service
hermes update --check --channel stable
uv run ansible-playbook -i inventory /tmp/hermes-v0231-pins.yml --syntax-check
uv run ansible-playbook -i inventory /tmp/hermes-v0231-pins.yml --check
git diff --check
```

Beide Builds exit=0; sechs gezielte Compose-Aktivierungen exit=0 (Local zunächst fehlende
Berechtigung auf geschützte Env-Datei, vor Mutation abgebrochen; korrekt mit sudo erfolgreich).
Syntax/diff checks erfolgreich. Pin-Check zweimal wiederholt, zuletzt beide Hosts:
`ok=2 changed=0 unreachable=0 failed=0`. Keine Änderungen an Caddy/DNS/Auth oder fremden Diensten.
Caddy-/Tailscale-Sidecars laufen seit 02.11.2026, keine Sidecar-Neustarts.

## Vorübergehende Störung beim nativen Quellbuild – behoben

Während des Bare-Metal-Webapp-Builds antwortete Hetzner zeitweise nicht auf SSH/HTTPS/Tailnet.
Mehrere Gateways starteten ungeplant neu (Bare Metal, Hausfee, Marian, Anna, Sabine);
Container selbst wurden dabei nicht neu gestartet. Nativer Gateway-Journal enthält Watchdog-
Ereignisse; gezielte Kernel-Abfrage zeigte keinen OOM-Nachweis. Ursache nicht abschließend
nachgewiesen, zeitlicher Zusammenhang mit Build unter knapper RAM-Reserve.

Nur temporäre Update-Unit begrenzt/gestoppt; Stop über bestehenden öffentlichen SSH-Zugang
mit bekanntem Hostschlüssel erfolgreich. Kein Host-Reboot, kein absichtlicher Gateway-Kill.
Exaktes offizielles Release-Webapp-Bundle aus aktualisiertem Image nach
`apps/desktop/dist-webapp` übernommen, vorheriges Bundle privat aufgehoben.
`source_product_current`: webapp=true, web=true, tui=true. Kein Core-Patch, keine Desktop-Pakete.
Native Fortsetzung unter unabhängiger `hermes-v0231-finish.service` (1GiB/600s): exit=0,
complete=true, failed=false, building=false. Erstunit `hermes-v0231-upgrade.service` war
im Build unterbrochen; private Logs/Exit-Dateien unter
`/home/daniel/.hermes/backups/v0231-20261116/`.
Dashboard separat durch `hermes-v0231-dashboard-activate.service` aktiviert, exit=0.
Bereits gesundes neues Gateway nicht nochmals neu gestartet. Danach alle betroffenen
HTTPS/Auth/API/WS-Tests, Runtime-/Session-Prüfungen erneut bestanden. **Keine Rollout-Blocker offen.**

## Verifizierte HTTPS-Adressen

| Instanz | Dashboard | Native Webapp |
| --- | --- | --- |
| Daniel | https://hermes-baremetal.kirelabs.org | https://webapp.hermes.kirelabs.org |
| Local | https://hermes-local.kirelabs.org | https://hermes-local-webapp.kirelabs.org |
| Hausfee | https://dashboard.multipurpose.kirelabs.org | https://webapp.multipurpose.kirelabs.org |
| Marian | https://dashboard.marian.kirelabs.org | https://webapp.marian.kirelabs.org |
| Nele | https://dashboard.nele.kirelabs.org | https://webapp.nele.kirelabs.org |
| Anna | https://dashboard.anna.kirelabs.org | https://webapp.anna.kirelabs.org |
| Sabine | https://dashboard.sabine.kirelabs.org | https://webapp.sabine.kirelabs.org |
