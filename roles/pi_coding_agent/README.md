# Persönliche Pi-Clients

`pi-fleet.yml` verwaltet Daniels Pi-Installation auf NUC, Dashserv und AI Lab.
Paket- und Node-Pins stehen in `group_vars/all/pi_litellm.yml`; Gateway-URLs
kommen aus `group_vars/all/services.yml`.

```bash
uv run ansible-playbook pi-fleet.yml
uv run ansible-playbook pi-fleet-op.yml
uv run ansible-playbook pi-fleet-credentials.yml --check
uv run ansible-playbook pi-fleet-credentials.yml
```

Die Installation verwendet npm `@earendil-works/pi-coding-agent` und den nativen
Pi-Paketmanager für `npm:pi-provider-litellm`. AI Labs bestehender NVM-Prefix
wird wiederverwendet. Hosts ohne diesen Pi-Prefix erhalten eine private,
SHA256-geprüfte Node-Distribution und einen eigenen npm-Prefix unter
`~/.local/share`; System-Node bleibt unverändert. `~/.local/bin/pi` startet
diese Installation. Die Rolle ruft keine interaktiven Shell-Startdateien auf.

## Zugangsdaten

Das Credentials-Playbook koordiniert bewusst alle drei persönlichen Clients
von AI Lab aus. Nur dort wird der vorhandene autorisierte `op-sa` verwendet.
Es verwaltet die Modelle-only-Keys `pi-local` und `pi-remote` bei Daniels
bestehendem Benutzer und Team, ohne deren Berechtigungen zu erweitern.
Die Schlüssel liegen in 1Password:

- `op://homelab/Pi Local LiteLLM/credential`
- `op://homelab/Pi Remote LiteLLM/credential`

Beim Deployment werden die Werte innerhalb eines Prozesses aufgelöst und über
bestehende SSH-Verbindungen ausschließlich per stdin übertragen. Pi erhält
native `api_key`-Einträge für `litellm` und `litellm-remote` in
`~/.pi/agent/auth.json`, Modus `0600`. Die Settings enthalten keine Schlüssel
und keinen Laufzeitaufruf von 1Password. Die Schlüssel sind für Daniels drei
Clients gemeinsam; ein Widerruf eines Schlüssels betrifft alle drei Clients
des jeweiligen Gateways.

Andere Provider-Zugangsdaten, Standardmodell, persönliche Pakete und Sitzungen
bleiben erhalten. Vor Auth-/Settings-Änderungen entstehen private Sicherungen
neben den Dateien (`*.before-pi-credentials-*.json`, `0600`). Bestehende lokale
LiteLLM-OAuth-Einträge auf AI Lab bleiben in dieser Sicherung erhalten; die
serverseitigen OAuth-Grants werden nicht verändert.

`pi-fleet-op.yml` installiert zusätzlich die vorhandene 1Password-CLI-Rolle
auf NUC/Dashserv. Es kopiert keinen Service-Account. Ein fehlender lokaler
Service-Account blockiert Pi nicht, da die Laufzeit native Schlüssel verwendet.
`pi-remote-key.yml` ist der Kompatibilitätseinstieg zum aktuellen
Credentials-Playbook.

## Verwendung und Prüfung

In einer laufenden Pi-Sitzung nach Abschluss einer Antwort `/reload` ausführen.
`/model` bietet lokale Modelle unter `litellm`, Internetmodelle unter
`litellm-remote`. Für einen gezielten Katalogrefresh:

```text
/litellm-refresh litellm
/litellm-refresh litellm-remote
```

Die persönlichen Schlüssel erlauben Modelle, keinen MCP-/Admin-Zugriff.
MCP-Berechtigungen sind separat zu vergeben; diese Rolle weitet sie nicht aus.

Stand 2026-11-01: Alle drei Hosts melden Pi 1.4.0 und Provider 4.7.1.
Beide Katalogrefreshes und je ein nativer `home-hermes`- sowie
`gpt-6.1-sol-cpa`-Aufruf lieferten auf jedem Host Exit 0 und Antwort `OK`:
sechs echte Modelltests, ohne Tools, Kontextdateien oder gespeicherte Sitzung.
Beide Schlüssel erhalten für `/key/list` und `/mcp/` HTTP 403.
Der erneute Installations-Check meldete auf allen Hosts `changed=0`.

NUC-Downloads scheiterten zunächst mit TLS-Übertragungsfehlern; begrenzte
Wiederholungen waren erfolgreich. Keine TLS-Prüfung oder Netzwerkroute wurde
geändert. Es gab keine Gateway-Neustarts oder Änderungen an CPA/OAuth-DBs.

Rollback: ausschließlich betroffene Provider-Einträge aus der passenden
privaten Sicherung übernehmen. Keine vollständigen Dateien über später
geänderte persönliche Einstellungen zurückspielen. Neu installierte Runtime-
Verzeichnisse sind von System-Node und AI Labs NVM-Installation getrennt.

Paketquellen: [Pi](https://github.com/earendil-works/pi),
[LiteLLM-Provider](https://github.com/balcsida/pi-provider-litellm),
[offizielle Node-Prüfsummen](https://nodejs.org/dist/v25.0.0/SHASUMS256.txt).

## CPA metadata and context limits

CPA aliases stay in `group_vars/all/llms.yml`. When their backend spelling does
not match LiteLLM's catalog, set `model_info.base_model` to the canonical vendor
model without changing `litellm_params.model` or the public alias. Only record
numeric overrides for actual CPA-specific limits. CPA's upstream registry is
https://github.com/router-for-me/models/blob/main/models.json; check the actual
provider section, not just a similarly named native API entry.

The independent remote gateway does not inherit local config renders. Apply
metadata for existing remote aliases with:

```bash
uv run ansible-playbook litellm-remote-model-metadata.yml --check
uv run ansible-playbook litellm-remote-model-metadata.yml
```

This merges model metadata only, keeps remote routes and credentials, creates a
private config backup, and reloads only the proxy with its running image. A
second check should report no changes. Verify `/model/info` using the client key
and Pi's actual discovery: an alias appearing in `/v1/models` is insufficient.

Provider 4.7.1 takes the smaller of proxy and built-in catalog limits unless
`LITELLM_TRUST_PROXY_LIMITS=1` is present in its process environment. This option
uses proxy limits first, keeping catalog fallback for absent fields. Refresh
`/litellm-refresh litellm-remote` after changing metadata; an existing session
can retain the previously selected model object.
