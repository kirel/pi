# LiteLLM segregation: phased rollout

**Aktueller Stand (abschließender n8n-Nachtrag 2026-10-31): n8n und Remote-
LiteLLM sind ausschließlich über Dashserv-Tailnet erreichbar. Öffentliche
n8n-DNS-Antwort zeigt jetzt ebenfalls die Tailnet-IP; öffentliche Caddy-
Portpublikation und Firewallausnahme wurden entfernt. Der vorhandene
Dashserv-Resolver versorgt n8n ohne NUC-Abhängigkeit für öffentliche Provider
und die beiden lokalen Cloud-Service-Namen. LAN- und Dashserv-Shopping-
Leseaufrufe sind bestätigt. Historische Zwischenstände unten, insbesondere
öffentliche n8n-Freigabe und NUC-DNS-Bindung, sind damit überholt.
Lokales LiteLLM/T3 bleiben lokal; CPA-Verbraucher und DIYFPV-Anbieterlimit sind
separate offene Punkte. Backup-Pi bleibt unerreichbar und wurde nicht repariert.**

## Applied checkpoint: Phase 1

This section records the initial pilot. Phase 3 below supersedes its Todoist
client placement; the gateway-wide catalog remains unchanged.

On 2026-10-31 Local Hermes on AI Lab was changed to two direct, selected MCP
connections. The owning configuration is `group_vars/ailab_ubuntus.yml`:

- `litellm`: local Home Assistant, shopping, Todoist and DIYFPV. Existing
  `mcp__litellm__shopping_*` and HA skill/tool references remain valid.
- `litellm_remote`: remote Fetch, Tavily and Google Maps. These now have the
  `mcp__litellm_remote__*` prefix. No old explicit references to these moved
  tool names were found in the inspected local/family skills.

The installed native Hermes client connected both endpoints (60 local tools,
15 remote tools including utility wrappers). Its registered Remote Fetch and
local shopping-snapshot handlers both completed successfully. Model, speech,
image, personal settings and MCP authority were preserved. Both connections
use the existing local-agent credential; no key was copied or rotated.

Initially the container could not reach remote HTTPS although the AI-Lab host
could. Its managed `HERMES-EGRESS` chain rejected Tailnet destinations. The
existing `hermes_docker_additional_proxy_ips` mechanism now allows only TCP 443
to `100.121.44.75` from its existing agent subnet. The live persistent script
and chain gained exactly that rule; all previous rules remain. No router,
DNS, public exposure or general Tailnet permission was changed.

Only `hermes-local` was restarted, retaining its container ID and image ID.
The initial ten-second remote MCP connection budget failed native discovery;
the pilot uses the existing sixty-second standard after a successful test.
No image pull/build/upgrade or gateway/database restart occurred.

## Shared declarative catalog

`roles/llm_tools/defaults/main.yml` remains the single MCP definition catalog.
`litellm_mcp_site_owners` assigns each name to one gateway; T3 remains remote
for its existing per-user OAuth state. `litellm_mcp_site` defaults to `all`,
retaining the current baseline. The selected catalog feeds gateway YAML,
image package selection and the stdio command allowlist. Missing owners,
unknown names and invalid sites fail validation rather than dropping tools.

Both gateways still have their existing 53 model entries and 19 MCP entries.
No global catalog removal was deployed. The remote runtime is an evolved
snapshot: its future reconciliation must preserve OAuth, keys, databases and
provider state. This checkpoint does not implement that reconciliation or
change model routing. No independent model/MCP backend was added.

## Validation

Using the existing local-agent credential on AI Lab and then inside its
container, local `home-hermes` and remote `gpt-6-astra-cpa` returned successful
minimal completions. Local HA `GetDateTime` and shopping snapshot reads
succeeded. The installed native Hermes MCP client additionally proved
`mcp__litellm_remote__fetch_fetch` and
`mcp__litellm__shopping_shopping_snapshot`; personal results were not printed.
Local Hermes `/health` and `/v1/models` returned HTTP 200 after restarting.

Remote Todoist discovery exposed exactly the seven existing allowed tools.
Discovery selecting unauthorized HA-admin/Craft/T3/ComfyUI returned HTTP 401;
an unauthorized HA-admin call returned `isError: true`. No permissions were
expanded. DIYFPV did not appear in the selected remote discovery response,
so it remains on the original client connection pending investigation.

An isolated native-client test replaced only its in-memory remote URL with
an unreachable loopback endpoint, without credentials. Discovery completed in
24.9 seconds: local connected, remote failed, local HA read still succeeded.
No production configuration, WAN, router or service outage was used for this
test. This proves isolation of local tool use, not zero startup delay.

Three tests pass: catalog partition, fail-closed ownership and byte-identical
baseline MCP/Dockerfile rendering. Ansible syntax and `git diff --check` pass.
The Autoheal task-file hunk belongs to separate work and was preserved; the
stdio reference was edited only after that run completed.

## Backups and rollback

NUC, Dashserv and AI Lab each have a private config backup at
`/var/backups/20261031-litellm-segregation/config.yaml` (directory 0700, file
0600), respectively local LiteLLM, remote LiteLLM and Local Hermes. No database
or OAuth state was changed or restored. AI Lab also retains
`hermes-docker-firewall`, `HERMES-EGRESS.before` and `hermes-image-id` there.

Pilot rollback, if those files have not subsequently diverged:

1. On AI Lab restore the saved Local Hermes config to
   `/opt/hermes-agents/local/data/config.yaml`, preserving its existing
   UID/GID 10000 and mode 0600, and restart only `hermes-local`.
2. Restore the saved `/usr/local/sbin/hermes-docker-firewall` content and remove
   exactly the added live rule with:
   `iptables -D HERMES-EGRESS -s 172.30.50.0/24 -d 100.121.44.75/32 -p tcp --dport 443 -j ACCEPT`.
   Do not restore or flush the whole firewall.
3. Remove only this pilot's `hermes_docker_additional_proxy_ips` and
   `hermes_docker_managed_mcp_servers` overrides from `group_vars/ailab_ubuntus.yml`.
   Keep `litellm_mcp_site: all`. Do not revert whole mixed working-tree files.

No LiteLLM database/config restoration is needed for this pilot. Before a
later cutover, take fresh backups; do not overwrite newer target state with
this checkpoint or an old NUC snapshot.

## Next gates

- Resolve remaining actual local cloud/CPA callers and unassigned recent usage;
  Agentgateway's direct CPA routes were migrated in Phase 2 below.
- Keep Open WebUI, image generation and local/remote speech paths intact until
  their explicit per-client cutover tests pass.
- Confirm DIYFPV availability, n8n migration acceptance and direct MCP clients.
  Shopping still depends on the NUC ingress; its backend was not moved here.
- Implement state-preserving remote catalog reconciliation before activating
  site selection. Keep T3's current remote OAuth working and Craft/family
  identities separate. Test each permitted and forbidden path.
- Do not remove local CPA/keeper, cloud fallbacks/wildcard or remote LAN routes
  while their live consumers remain unresolved.

## Phase 2: Agentgateway umgesetzt (2026-10-31, 09 UTC)

Der identifizierte lokale Client `agentgateway` verwendete zwei Cloudmodelle
direkt über NUC-CPA. Diese beiden Routen laufen jetzt über
`https://litellm-remote.kirelabs.org/v1`. Das ist kein Nachweis, dass die
unklaren Sprachnamen „Pay-Agent“ oder „Airbus“ diesen Client bezeichnen;
deren Identität bleibt offen.

| Client-Alias | Vorher | Jetzt |
| --- | --- | --- |
| `gpt-6.1-sol-cpa` | NUC-CPA, Modell `gpt-6.1-sol` | Dashserv LiteLLM, gleichnamiger Alias |
| `gemini-3.8-flash-high-cpa` | NUC-CPA, Modell ohne `-cpa` | Dashserv LiteLLM, gleichnamiger Alias |
| `home-hermes` | direkt LlamaSwap | unverändert |
| `home-embed` | direkt LlamaSwap | unverändert |

Der dedizierte Remote-Key `agentgateway` erlaubt ausschließlich diese beiden
Cloudmodelle sowie `/v1/models`, `/v1/chat/completions` und `/v1/responses`.
Er enthält keine MCP-Grants. Sein Wert liegt nur verschlüsselt im Repository
und privat im bestehenden Provider-Envfile. Agentgateway erhält keinen
CPA-Schlüssel mehr. Andere Remote-Keys und OAuth-Zustände wurden nicht
verändert; insbesondere wurde kein Datenbank-Snapshot eingespielt.

Die Rolle enthält einen idempotenten Abgleich genau dieses Keys sowie eine
abgesicherte Migration ausschließlich der ursprünglichen beiden CPA-Routen.
Abweichende CPA-Routen oder zusätzliche Verwendungen des alten Credentials
blockieren die Migration. UI-Einstellungen, lokale Modelle und MCP-Targets
bleiben erhalten. Die ursprüngliche Konfiguration wird vor der Migration
privat gesichert. Der erstmalige Seed bleibt `force: false`.

### Live-Nachweise

Alle Tests liefen über den tatsächlichen Client-Endpunkt
`https://agentgateway.kirelabs.org/v1`, soweit nicht anders angegeben:

| Prüfung | Ergebnis |
| --- | --- |
| Modellliste | HTTP 200, dieselben vier Client-Aliase |
| Chat GPT und Gemini | jeweils HTTP 200 mit einer Completion |
| Chat `home-hermes` | HTTP 200 |
| Embedding `home-embed` | HTTP 200, ein Vektor |
| GPT Responses, reasoning low | HTTP 200, completed |
| Responses, reasoning none | HTTP 400, auch beim alten direkten CPA-Pfad |
| Remote-Key: nur seine Modellliste | HTTP 200, genau zwei Modelle |
| Remote-Key: `home-hermes` | HTTP 403 |
| Remote-Key: MCP-Discovery | HTTP 403 |
| Remote-Key: `/key/list` | HTTP 403 |

Die Remote-Spend-Metadaten enthalten die erfolgreichen Cloud-Aufrufe unter
`agentgateway`; es wurden keine Gesprächsinhalte ausgegeben. Ein struktureller
Vergleich mit dem Backup bestätigte unveränderte lokale Modelle und alle
Einstellungen außerhalb der beiden Cloud-Routen. Die Container-Umgebung
enthält `LITELLM_API_KEY`, nicht mehr `CPA_API_KEY`.

Ausgeführte begrenzte Deployments:

```sh
.venv/bin/ansible-playbook agentgateway.yml --tags agentgateway-remote-key,agentgateway-provider-env --limit homelab-nuc
.venv/bin/ansible-playbook agentgateway.yml --tags agentgateway-cloud-migration --limit homelab-nuc
```

Anschließend native Validierung mit
`/app/agentgateway -f /config/config.yaml --validate-only` und ausschließlich
Agentgateway mit Compose `--no-deps --pull never --no-build --force-recreate`
neu erzeugt. Ein privates Override fixierte das zuvor laufende Image:
`sha256:be169f9fd4f6f11716662a35a43380e37628b0008e1769dc3dbca788c1356793`.
Der erneute Lauf der drei Tags ergab `changed=0`. Kein anderer Container
wurde durch diese Phase neu gestartet. Local LiteLLM, `cli-proxy-api` und
`cpa-usage-keeper` laufen weiter. Vier Migration/Policy-Tests und drei
Katalogtests sowie Syntaxprüfung und `git diff --check` bestanden.

Nicht getestet: Streaming und Modell-Toolcalls über Agentgateway, visuelle UI,
echte WAN-Ausfälle. Keine persönlichen Daten wurden geschrieben.
Normale Modellaufrufe erzeugen wie üblich Nutzungsmetadaten.

### Sicherung und Rollback dieser Phase

Auf dem NUC liegt `/var/backups/20261031-agentgateway-remote` mit Modus 0700:
`config.yaml`, `provider.env`, `compose.yaml`, konsistente SQLite-Sicherung
`data.db`, `runtime.json` und `image.override.yml`, jeweils privat.
Die SQLite-Sicherung wurde über die SQLite-Backup-API erstellt.

Bei einem Rollback zunächst neuere UI-Änderungen prüfen/sichern. Dann nur
Konfiguration und Provider-Envfile aus dieser Sicherung zurückspielen,
ursprüngliche Eigentümer/Modi erhalten und Agentgateway mit dem gesicherten
Image-Override und `--pull never --no-build --no-deps` neu erzeugen.
Die SQLite-Datei braucht für das Zurücksetzen der Routen keinen Restore.
Den Rollback auch in den eigenen Rollenänderungen abbilden, damit der nächste
Deploy die neue Route nicht erneut aktiviert. Der dedizierte Remote-Key kann
zunächst unbenutzt bleiben; andere Keys/OAuth/DB keinesfalls zurücksetzen.
Der Rollback ist vorbereitet, nicht produktiv ausgeführt.

### Aktueller Umfang und verbleibende Schritte

**Local LiteLLM ist weiterhin nicht local-only.** Beide laufenden
`/app/config.yaml` wurden nach dieser Phase erneut selektiv gelesen:
je 53 Modelle einschließlich `*` und dieselben 19 MCP-Namen.
Das belegt Konfiguration, nicht erfolgreiche Nutzung aller Einträge.
Die Client-Migration entfernt noch keinen Backend-Prozess und spart daher
noch keine nachgewiesene feste RAM-Menge.

1. Weitere konkrete lokale Cloud-/CPA-Verbraucher zuordnen und einzeln testen.
   Agentgateway ist erledigt; unbekannte Aliase oder fehlende jüngere Logs
   sind keine Freigabe zum Abschalten.
2. Weitere Local-Hermes-Werkzeuge nur nach nativer Discovery, gelesenem
   Tool-Aufruf und Prüfung der Skill-Präfixe auf den Remote-Endpunkt legen.
   Shopping/DIYFPV bleiben am Pilotstand. Todoist wurde in Phase 3 unter
   Beibehaltung der sieben erlaubten Tools auf den Remote-Endpunkt gelegt.
3. Erst nach diesen Verbrauchernachweisen den Remote-Katalog aus derselben
   Quelle zustandserhaltend abgleichen und die Standortauswahl aktivieren.
   T3 bleibt wegen seines OAuth-Zustands remote. Craft und Craft Family
   bleiben getrennte IDs; keine OAuth-Föderation und keine Rechteerweiterung.
4. Erst danach lokale Cloud-Wildcards/Fallbacks und belegbar ungenutzte
   MCP-Einträge entfernen. CPA/keeper bleiben bis zum vollständigen
   Nutzungsabschluss. Open WebUI, Sprach-/Bildpfade und n8n-Abnahme sind
   weiterhin eigene offene Prüfungen.

Bei Dashserv/WAN-Ausfall bleiben Agentgateways direkte lokale Modell- und
Embedding-Routen bestehen; seine Cloud-Routen schlagen fehl und fallen nicht
auf NUC-CPA zurück. Das gilt bei funktionierendem LAN, NUC/Caddy und AI Lab.
Für den Hermes-Piloten wurde die Unabhängigkeit lokaler HA-Aufrufe bereits
mit isoliert unerreichbarem Remote-Endpunkt geprüft; Startup-Verzögerung
bleibt möglich. Shopping ist wegen des NUC-Ingress trotz Remote-Backend
noch nicht unabhängig vom Heimnetz.

### Selektives Laufzeitinventar nach Phase 2

Beide Gateways haben dieselben Modellnamen (Reihenfolge unterschiedlich):

- `Qwen3.6-35B-A3B-Instruct`
- `Qwen3.6-35B-A3B-Instruct-nothink`
- `Qwen3.8-27B-Instruct-AutoRound-vLLM`
- `Qwen3.8-27B-Instruct-AutoRound-vLLM-nothink`
- `Qwen3.8-Flash-Next-IQ2_XS-Strata`
- `Qwen3.8-Flash-Next-IQ3_XXS-Strata`
- `Qwen3.8-Flash-Next-IQ3_XXS-Strata-nothink`
- `Qwen3.8-Flash-Next-IQ2_XS-Strata-3GPU`
- `Qwen3.8-Flash-Next-Q3-3GPU`
- `Qwen3.8-Flash-Next-Q3-3GPU-nothink`
- `qwen3-embedding`
- `whisper-large-v3-turbo-q8-crispasr`
- `qwen3-tts`
- `qwen3-tts-design`
- `openai/gpt-5.5`
- `anthropic/claude-haiku-4.5`
- `anthropic/claude-sonnet-4.6`
- `anthropic/claude-opus-4.8`
- `deepseek/deepseek-v4-flash`
- `deepseek/deepseek-v4-pro`
- `google/gemini-3.5-flash`
- `google/gemini-3.1-flash-lite`
- `home-asr-stream`
- `gpt-6-astra-cpa`
- `gpt-6.1-sol-cpa`
- `gpt-6-sol-cpa`
- `gpt-6-luna-cpa`
- `gemini-4-argon-high-cpa`
- `gemini-3.8-flash-high-cpa`
- `glm-5.3-flash-openrouter`
- `gpt-5.6-sol-cpa`
- `gpt-5.6-terra-cpa`
- `gpt-5.6-luna-cpa`
- `gpt-5.5-cpa`
- `claude-opus-5-5-high-cpa`
- `claude-sonnet-5-5-high-cpa`
- `gemini-3.1-pro-low-cpa`
- `gemini-3.6-flash-high-cpa`
- `grok-4.5-cpa`
- `gpt-image-2-cpa`
- `gpt-image-2`
- `gpt-image-2.5-sunburst-cpa`
- `gpt-image-2.5-sunburst`
- `gpt-image-2.5-flare-cpa`
- `gpt-image-2.5-flare`
- `gemini-3.1-flash-image-cpa`
- `grok-imagine-image-cpa`
- `grok-imagine-image-quality-cpa`
- `grok-imagine-video-cpa`
- `grok-imagine-video-1.5-preview-cpa`
- `glm-5.3`
- `glm-5.3-flash`
- `*`

MCP-Inventar beider Gateways und noch nicht aktivierte Zielzuordnung:

| Namen | Ziel | Bindung / offener Nachweis |
| --- | --- | --- |
| `hamcp`, `home_assistant` | lokal | HA im LAN bzw. bestehendes HA-MCP-Netz; Credentials und Kontrollrechte erhalten |
| `immich`, `comfyui`, `wangp` | lokal | LAN-Medien/GPU-Dienste; stdio-Pakete bzw. HTTP-Ziel nicht blind verlagern |
| `dozzle` | lokal | privates Tailnet-Ziel, Monitoring-Berechtigung; kein öffentliches SaaS |
| `fetch`, `tavily`, `google_maps` | remote | beim Local-Hermes-Piloten direkt remote verbunden |
| `diyfpv` | remote vorgesehen | öffentliches API, aber fehlende Discovery im Pilottest ungeklärt |
| `todoist` | remote vorgesehen | vorhandene sieben Shopping-Tools und nachgelagerte Authentisierung erhalten |
| `github`, `regfish`, `notion` | remote vorgesehen | Internet-APIs; Credential-/Benutzerbindung vor Client-Cutover prüfen |
| `craft`, `craft_family` | remote vorgesehen | getrennte Identitäten trotz gleicher Anbieter-Domain |
| `n8n`, `shopping` | remote vorgesehen | Bridge: Backend remote, NUC-Ingress und Migrationsabnahme bleiben relevant |
| `t3_code` | remote vorläufig | Bridge zum lokalen T3-Ziel, bestehende Remote-OAuth-Zustände erhalten |

Diese Zuordnung schaltet nichts global ab. Internetnutzung allein ist kein
Nachweis, dass ein Prozess ohne seine privaten Netze, lokalen Dateien,
Subprozesse oder benutzerspezifische Authentisierung umziehen kann.

## Phase 3: Todoist im lokalen Hermes remote (2026-10-31, 09:35 UTC)

Nur der bestehende Client `hermes-local` auf AI Lab wurde erweitert. Die
deklarative Auswahl in `group_vars/ailab_ubuntus.yml` ist jetzt:

| Verbindung | Gateway | Ausgewählte MCP-Server |
| --- | --- | --- |
| `litellm` | `https://litellm.kirelabs.org/mcp/` | `home_assistant,shopping,diyfpv` |
| `litellm_remote` | `https://litellm-remote.kirelabs.org/mcp/` | `fetch,tavily,google_maps,todoist` |

Beide Verbindungen benutzen weiter denselben bereits vorhandenen Client-Key.
Keine Key-/Team-/Tool-Grants, IDs oder nachgelagerten Credentials wurden
geändert. Die Todoist-Definition verwendet einen bestehenden serverseitigen
Bearer; diese Phase hat keine Benutzer-OAuth-Daten übertragen oder angelegt.
Craft, Craft Family und T3 blieben unverändert.

### Vorprüfung, Umsetzung und Reichweite

Vor der Umstellung boten beide Gateways genau die sieben bestehenden
Todoist-Shopping-Tools an. `todoist-find-tasks` mit `filter: all, limit: 1`
war auf beiden Seiten erfolgreich und lieferte dieselbe Task- und Projekt-ID.
Es wurden nur Anzahl und Gleichheit ausgegeben, keine IDs oder Inhalte.
Der nicht erlaubte Leseaufruf `todoist-find-projects` wurde auf beiden Seiten
mit MCP `isError: true` abgewiesen. Discovery alleine war also nicht die
Freigabe für den Umzug.
Eine Admin-Discovery auf Dashserv bestätigte anschließend, dass der getestete
verweigerte Leseaufruf tatsächlich im vollständigen Todoist-Katalog existiert
(47 Tools); die Client-Discovery blieb auf sieben Tools begrenzt.

Die Suche in den tatsächlich geladenen Skill-Verzeichnissen fand feste alte
Toolnamen. Drei lokale gelernte Skills verwenden jetzt
`mcp__litellm_remote__todoist_*`. Die gemeinsame Einkaufsreferenz beschreibt
beide Präfixe abhängig vom jeweiligen Client und funktioniert dadurch weiter
für noch nicht umgestellte Familien-Clients. Geändert wurden ausschließlich:

- `/opt/hermes-agents/local/data/skills/weak-agent-reviewer-self-discipline/SKILL.md`
- `/opt/hermes-agents/local/data/skills/software-development/hermes-tool-availability-troubleshooting/SKILL.md`
- `/opt/hermes-agents/local/data/skills/software-development/mcp-toolset-freshness-check/SKILL.md`
- `/home/daniel/projects/agent-skills/skills/family/einkaufsliste/references/official-todoist.md`

Das externe Skills-Checkout war schon vorher dirty (Einkaufs-Skill geändert,
Referenzverzeichnis untracked). Diese Arbeit blieb erhalten; nur eine Zeile
der Referenz wurde ersetzt, nichts committed oder gepusht. Eigentümer und
Dateimodi aller vier Dateien blieben gleich. Die drei lokalen Skills gehören
zum persistenten Hermes-Zustand, nicht zu einem Git-Checkout.

Eine private temporäre Kopie wurde zuerst mit Hermes' eigener
`set_config_value`-Funktion gerendert und strukturell geprüft. Anschließend
wurden dieselben beiden `mcp_servers.<name>.headers.x-mcp-servers`-Werte mit
dieser nativen Config-Set-Funktion live gesetzt. Der Vergleich bestätigte:
keine weiteren Konfigurationswerte verändert. Im Pi-Repository wurden dafür
nur die zwei Auswahllisten angepasst.

Vorher meldete `/health/detailed`: `active_agents=0`, `gateway_busy=false`,
`active_api_runs=0`, keine Delegationen oder ausstehenden Process-Completions.
Nur `docker restart hermes-local` wurde ausgeführt; Container-ID und Image-ID
blieben identisch. Nach der Startphase antwortete `/health/detailed` mit
HTTP 200 und `status: ok`. Keine Images, Pakete oder Sidecars wurden verändert.

### Native Client-Prüfung und Ausfallverhalten

Die installierte Hermes-Version lud nach dem Neustart die produktive
Konfiguration und registrierte 53 lokale und 22 entfernte Werkzeuge inklusive
Utility-Tools. Alle sieben Todoist-Tools waren ausschließlich unter
`mcp__litellm_remote__todoist_*` vorhanden. Die registrierten nativen Handler
führten diese vier Leseaufrufe erfolgreich aus:

- `mcp__litellm_remote__todoist_find_tasks`
- `mcp__litellm_remote__fetch_fetch`
- `mcp__litellm__home_assistant_llm__GetDateTime`
- `mcp__litellm__shopping_shopping_snapshot`

Für einen separaten Testprozess wurde ausschließlich dessen In-Memory-
Remote-URL auf einen nicht erreichbaren Loopback-Port gesetzt und der
Remote-Header geleert. Discovery dauerte 7,2 Sekunden; der lokale HA-Aufruf
funktionierte, Todoist war nicht verfügbar und fiel nicht auf lokal zurück.
Produktionskonfiguration, WAN und Router wurden dafür nicht verändert.

Die offizielle [Hermes-Toolreferenz](https://hermes-agent.nousresearch.com/docs/reference/tools-reference)
beschreibt die serverabhängigen MCP-Präfixe. Maßgeblich für diesen Rollout
waren die tatsächlich registrierten Namen der installierten Version.
Ansible-Syntaxprüfung und `git diff --check` bestanden. Die Syntaxprüfung
meldete lediglich die bestehenden nicht im Inventory vorhandenen Gruppen
`virtualhere` und `mic_satellites`.

### DIYFPV und verbleibende Verbraucher

Zusätzliche begrenzte Probes ergaben auf NUC und Dashserv identisch:
Admin-Discovery mit Auswahl `diyfpv`: HTTP 200, null Werkzeuge. Ein direkter
MCP-Initialize-Aufruf am konfigurierten Anbieter-Endpunkt mit dessen jeweils
vorhandener serverseitiger Authentisierung: HTTP 403. Dies ist kein Beleg für
die genaue Ursache (Credential, Anbieterzugriff oder andere vorgelagerte
Policy). DIYFPV wurde deshalb weder umgestellt noch entfernt; kein Schlüssel
wurde ersetzt und keine Anmeldeumgehung versucht.

Eine begrenzte Read-only-SQL-Abfrage der lokalen Spend-Metadaten über die
letzten 24 Stunden zeigte weiterhin erfolgreiche Cloud-Modellaufrufe unter
`hermes`, `hermes-marian` und nicht zugeordneten Keys, zuletzt jeweils vor
dieser Phase. Auch lokale Cloud-Fehlversuche unter `hermes-ailab-local` waren
vorhanden. Diese historischen Aliase identifizieren keine heutigen Prozesse;
die Abfrage begründet kein Abschalten von CPA. Sie umfasste nur Alias,
Modellgruppe, Status, Anzahl und letzten Zeitpunkt, keine Payloads.

Die globale Standortauswahl bleibt `all`; es wurde kein MCP-Backend entfernt.
Local LiteLLM ist weiterhin nicht local-only. Shopping bleibt bis zur
gesonderten Abnahme an seiner bestehenden Client-Verbindung und behält die
NUC-Ingress-Abhängigkeit. Als nächste größere Schritte bleiben die Zuordnung
weiterer Cloud-Verbraucher einschließlich Open WebUI sowie der
zustandserhaltende Remote-Katalogabgleich vor globalen Entfernungen.

### Sicherung und Rollback der Phase 3

Private Sicherung auf AI Lab:
`/var/backups/20261031-hermes-todoist-remote` (0700). Darin liegen die vorherige
Hermes-Konfiguration und alle vier Skill-Dateien mit ihren ursprünglichen
absoluten Pfaden unterhalb des Sicherungsverzeichnisses, jeweils 0600;
`metadata.json` hält ursprüngliche UID/GID/Modi, `runtime.json` Container-/Image-ID.

Rollback nach Prüfung auf zwischenzeitliche Änderungen: die fünf gesicherten
Dateien mit ursprünglichen UID/GID/Modi wiederherstellen, die beiden
Auswahllisten in `group_vars/ailab_ubuntus.yml` auf den Phase-2-Stand setzen und
nur `hermes-local` ohne aktive Aufträge neu starten. Die drei lokalen Skills bekommen
dabei ihre früheren Toolnamen zurück. Die gemeinsame Referenz nicht pauschal
aus Git zurücksetzen, da schon vor dieser Phase Nutzeränderungen vorlagen.
Kein Datenbank-, Key- oder OAuth-Restore ist nötig. Der Rollback wurde
vorbereitet, nicht produktiv ausgeführt.

## Phase 4: Open WebUI außer Betrieb (2026-10-31, 10:33 UTC)

Daniel erklärte während der Verbraucherprüfung, Open WebUI nicht wirklich zu
benutzen und entfernen zu wollen. Daher wurde keine Gateway-Migration dieses
Clients vorgenommen. Sein Container ist entfernt; die Compose-Definition in
`roles/llm_tools/tasks/main.yml` enthält ihn nicht mehr. Eine eng getaggte
Absent-Task verhindert die Wiederanlage durch diese Rolle. Die vorher nur
für Open WebUI nötigen Verzeichnis-/Secret-Lesetasks wurden entfernt.

Vorherige selektive Bestandsprüfung: aktive Verbindung zu lokalem LiteLLM
`http://homelab-nuc.lan:4000`, deaktivierte direkte OpenRouter-Verbindung und
aktive Verbindung zu `https://hermes-local-api.kirelabs.org/v1`. STT/TTS waren
separat auf `http://ailab-ubuntu.lan:8001/v1` konfiguriert. Das war lediglich
Konfiguration, kein Nutzungsnachweis. Es existierte kein Open-WebUI-API-Key,
und API-Keys waren deaktiviert; es wurde keine Anmeldung umgangen.

Unmittelbar vor dem Stop meldete `docker stats --no-stream open-webui`
501,9 MiB Container-RAM bei einem Limit von 2 GiB. Dieser laufende Verbraucher
entfällt nun; daraus wird keine exakte Änderung des Host-Available-RAM abgeleitet.

Private Sicherung auf dem NUC: `/var/backups/20261031-open-webui-retired`
(0700), konsistentes `webui.db` über die SQLite-Backup-API und
`container-inspect.json`, jeweils 0600. Letztere Datei enthält geheime
Umgebungswerte und darf nicht ausgegeben werden. Das bestehende Image blieb
erhalten. Die ursprünglichen Daten/Uploads unter `/home/nuc/config/open-webui`
wurden nicht gelöscht.

Validierung vor dem Eingriff: Ansible-Syntax, `git diff --check` und ein
struktureller Vergleich der Compose-Definitionen. Ausschließlich `open-webui`
entfiel; alle anderen Dienste einschließlich `nuc-autoheal` blieben identisch.
Nach dem Check-Mode wurde nur Folgendes ausgeführt:

```sh
.venv/bin/ansible-playbook setup.yml --tags open-webui-retire --limit homelab-nuc
```

Ergebnis: `ok=3 changed=1 failed=0`. Keine Images wurden geladen/gebaut,
kein vollständiger llm-tools-Deploy ausgeführt. Die LiteLLM-, CPA-, Hermes-
und Agentgateway-Dienste wurden durch die Task nicht verändert.
Der erneute Check-Mode ergab `changed=0`. Live bestätigt: Container fehlt,
Port 3123 geschlossen, Originaldatenbank erhalten und SQLite `quick_check=ok`.
Beide LiteLLM-Readiness-Endpunkte antworteten mit HTTP 200, ebenso Hermes
direkt im Container. Eine zusätzliche Probe vom NUC konnte den in Open WebUI
gespeicherten Namen `hermes-local-api.kirelabs.org` nicht auflösen
(`gaierror: Name or service not known`). Dieser DNS-Pfad wurde nicht verändert
oder repariert; der interne Hermes-Healthcheck war erfolgreich.

**Verbliebene Metadaten:** DNS-/Caddy-Eintrag und Pocket-ID-Registrierung
bleiben vorerst bestehen. Die alte URL stellt damit keine laufende WebUI mehr
bereit. Die Entfernung dieser Einträge ist separate Restarbeit; die bereits
anderweitig geänderten Proxy-/DNS-/OIDC-Rollen wurden nicht breit ausgerollt.
Die automatisch am Container hängenden Homepage-Labels sind mit ihm entfernt;
ein UI-/Monitoring-Abgleich wurde in dieser Phase nicht durchgeführt.

Rollback: ausschließlich die Open-WebUI-Hunks dieser Phase zurücknehmen,
die Absent-Task dabei entfernen, und nur den früheren Dienst aus seiner
gesicherten Definition mit dem vorhandenen Image-ID wieder erzeugen
(`--pull never --no-build --no-deps`). Bind-Mount, Port, Umgebungsdateien und
Netzwerk müssen der privaten Sicherung entsprechen. Die Originaldaten sind
noch vorhanden; die Datenbank-Sicherung nur bei tatsächlichem Bedarf und
nach Prüfung auf neuere Änderungen zurückspielen. Kein LiteLLM-/OAuth-
Snapshot-Restore ist erforderlich. Rollback nicht produktiv ausgeführt.

Open WebUI ist damit kein verbleibender Migrationsblocker für die Trennung.
Die anderen noch nicht zugeordneten Cloud-Verbraucher, die gemeinsame
Remote-Katalogpflege und die globale Bereinigung bleiben offen.

## Phase 5: weitere Clients und gemeinsamer Remote-Katalog (31.10., 13 UTC)

Vier Cloud-Docker-Clients wurden tatsächlich umgestellt und jeweils mit
unverändertem Container und Image neu gestartet. Vor jedem Eingriff wurde
ein frischer Runtime-Status mit null aktiven Agenten geprüft. Die native
Hermes-Konfigurationsfunktion wurde zunächst in einem temporären Profil
ausgeführt; ein struktureller Vergleich erlaubte ausschließlich die vorgesehenen
MCP-Änderungen. Danach erfolgte der identische Eingriff am echten Profil.

| Client | Remote-Verbindung `litellm` jetzt | Neue lokale Verbindung `litellm_local` | Live-Nachweis |
| --- | --- | --- | --- |
| Marian | Fetch, Tavily, Maps, DIYFPV-Auswahl | WanGP | native Modellkatalog-Abfrage und Remote-Fetch erfolgreich |
| Nele | Fetch, Tavily, Maps, DIYFPV-Auswahl | WanGP | dieselben beiden nativen Leseaufrufe erfolgreich |
| Anna | Fetch, Tavily, Maps, DIYFPV-Auswahl | WanGP | dieselben beiden nativen Leseaufrufe erfolgreich |
| Hausfee (`multipurpose`) | Fetch, Tavily, Maps, DIYFPV, Shopping, Todoist, Craft Family | Home Assistant | native HA-Zeitabfrage und Remote-Fetch erfolgreich |

Die Auswahl eines Servers belegt nicht dessen Verfügbarkeit: DIYFPV bleibt
ein bereits festgestellter upstream-403-Fall. Keine dieser Änderungen repariert
DIYFPV oder behauptet eine erfolgreiche Craft-OAuth-Aktion.

Die nativen Tool-Präfixe für die verlagerten Werkzeuge beginnen nun mit
`mcp__litellm_local__`. In den überprüften persönlichen und eingebundenen
Global-/Friends-/Family-/Household-Skills dieser vier Clients fanden sich keine
festen alten Verweise auf ihre verlagerten HA-/WanGP-Werkzeuge. Keine Skills
wurden für diese vier Umstellungen geändert. Modelle und Cloud-Fallbacks
dieser Clients bleiben remote. Ihre bestehenden Keys, Teams, Benutzer und
OAuth-Zustände wurden nicht verändert.

### Positive und negative Berechtigungsprüfungen

Zusätzlich zur nativen Discovery wurden bekannte Server-IDs aus dem
authentifizierten `GET /v1/mcp/server` verwendet. Aufrufe über
`POST /mcp-rest/tools/call` ergaben für Marian, Nele und Anna jeweils:

- WanGP `wangp_models`, Suchbegriff `Wan`: HTTP 200, `isError=false`.
- Nicht gewährtes Home Assistant `llm__GetDateTime`: HTTP 403.
- Persönliches Craft: HTTP 403; kein Schreibaufruf ausgeführt.

Hausfee: Remote-Completion `gemini-3.8-flash-high-cpa` HTTP 200; native Discovery
weiterhin exakt sieben Todoist-Werkzeuge. Remote `find-tasks` war erfolgreich,
das ausgeschlossene `find-projects` antwortete 403. Persönliches Craft wurde
auf beiden Gateways abgewiesen. Craft Family und persönliches Craft bleiben
getrennte IDs/Grants. Inhalte der Todoist-Antwort wurden nicht ausgegeben.

Ein früher Diagnoseversuch über den MCP-2-Python-Client scheiterte bereits
am Handshake; eine rohe JSON-RPC-Antwort enthielt trotz HTTP 200 einen Fehler.
Diese Versuche wurden ausdrücklich nicht als Berechtigungsnachweis gewertet.
Die obigen REST-Tests mit gültigen IDs und positiver Kontrollabfrage ersetzen sie.

### Sabine, Haupt-Hermes und Pi

Sabine: Die native lokale HA-Zeitabfrage und Immich `get_statistics` wurden
erfolgreich geprüft. Direkte Craft-Konfiguration ist vorhanden und unverändert.
Die eigentliche Umstellung wurde vor einer Mutation abgebrochen, weil der
Runtime-Status einen aktiven Agenten meldete; dies war bei weiteren Prüfungen
weiterhin der Fall. Die dafür vorübergehend vorbereitete Ansible-Override wurde
wieder entfernt. Sabine bleibt vollständig auf ihrer bisherigen MCP-Verbindung.
Insbesondere ist ein erfolgreicher Statistikaufruf kein Nachweis, dass alle
Immich-Dateidownload-/Archivierungsabläufe einen Hostwechsel vertragen.

Haupt-Hermes: Der laufende Gateway und die manuelle Provider-Konfiguration
zeigen remote. Ein noch mit lokalem `OPENAI_BASE_URL` gestartetes Dashboard
wurde nach Idle-Prüfung separat neu gestartet; danach Dashboard HTTP 200 und
Remote-Adresse im Prozess. Eine minimale Remote-Completion mit dem nativen
Provider und dem bestehenden 1Password-Verweis war erfolgreich. Die erste
isolierte Probe ließ die reguläre `.op.env`-Initialisierung aus und erzeugte
dadurch 401 bzw. eine irreführende 1Password-Anmeldemeldung. Mit diesem
vorhandenen Startpfad funktioniert die Anmeldung; **kein Auth-Blocker, keine
neue Anmeldung oder Credential-Änderung**. Der Gateway selbst wurde nicht
neu gestartet: Er bearbeitete bei der weiteren Prüfung eine aktive Anfrage.
Seine MCP-Verbindung bleibt vorerst remote, sein manuelles direktes Craft bleibt
erhalten. Drei persönliche Skill-Dateien referenzieren feste alte ComfyUI-/Immich-
Präfixe; diese müssen beim späteren MCP-Cutover gezielt angepasst werden.

Zusätzlicher konfigurierter Verbraucher: `DANIELS_SYNTHESIS_CRON_OPENAI_BASE_URL`
zeigt in Profil und beiden Prozessen noch auf den lokalen Gateway. Der konfigurierte
Cron-Modellname ist `openrouter/deepseek/deepseek-v4-flash`; ein minimaler Aufruf
mit seinem vorhandenen Runtime-Credential funktionierte remote. Das ist kein
Nachweis, dass dieser Cron die beobachteten GPT-CPA-Aufrufe verursacht. Der Cron
wurde nicht ausgeführt und seine Route wurde noch nicht umgestellt.

Auf AI Lab wurde der tatsächliche Pi-Client mit `pi-provider-litellm` gefunden.
`pi-litellm.yml` ergänzt idempotent den separaten Provider `litellm-remote` mit
`https://litellm-remote.kirelabs.org`, ohne Default-Modell, andere Provider,
Pakete oder die an die lokale URL gebundene OAuth-Anmeldung zu ändern.
Der Apply ergab `changed=1`. Der zusätzliche Provider ist noch nicht angemeldet;
eine Anmeldung wäre separat über den normalen Pi-Login nötig. Bestehender
Pi-Default ist `openai-codex`, nicht LiteLLM. Die Sprachnamen „Pay-Agent“ und
„Airbus“ bleiben unbestätigt; Pi bzw. Hermes werden ihnen nicht gleichgesetzt.

Home Assistant wurde nur gelesen: Die lokale LiteLLM-Integration enthält die
Subentry-Modelle `home-ha`, `home-smart`, `home-vision`. Daneben existieren
unverändert die separaten Integrationen `hermes-multipurpose` und `hermes-local`.
Konfiguration ist kein Nachweis der zuletzt tatsächlich verwendeten Assist-Pipeline.

### Gemeinsamer Katalog auf Dashserv

`litellm-mcp-catalog.yml` liest den vorhandenen zentralen Katalog und gleicht
ausschließlich öffentliche Routingfelder ab. Es importiert nicht die gesamte
lokale Rolle und führt keine DockerHub-Anmeldung, Installation oder Image-Builds
aus. Die erste Check-Mode-Fassung importierte noch die Rollenabhängigkeit
DockerHub (Check-Ergebnis `ok`, keine Änderung); das wurde vor dem Apply entfernt.

Destination-`env`, Auth-Felder, OAuth-Client-Geheimnisse, Server-IDs, alle Modelle
und übrigen Konfigurationsbereiche bleiben erhalten. Unbekannte/neue Server
werden abgewiesen; Entfernungen brauchen eine ausdrücklich bezeichnete Liste
der zuvor abgeschlossenen Verbraucher. Das ist keine OAuth-Föderation und kein
DB-Snapshot-Abgleich. Gegenwärtig bleibt die Auswahl `all`.

Check und tatsächlicher Apply auf Dashserv: `changed=0`, keine öffentlichen
Routingabweichungen, keine entfernten Server, kein Gateway-Neustart. Der
Neustartzweig ist damit noch nicht produktiv ausgeführt worden; er ist auf den
Proxy begrenzt und fixiert dessen aktuelles Image mit `--pull never --no-build
--no-deps`. Änderungen sichern vorher die private Zieldatei. Zehn gezielte
Katalog-/Migrations-Tests, Ansible-Syntax und `git diff --check` bestehen.

### Aktueller Bestand und Zielzuordnung

Der vollständige bereinigte Messstand steht in
[`litellm-segregation-inventory-2026-10-31.json`](litellm-segregation-inventory-2026-10-31.json).
Beide Gateways enthalten weiterhin **53 konfigurierte Modelleinträge**;
authentifiziertes `/v1/models` liefert jeweils **61 Namen einschließlich Aliassen**.
`/v1/mcp/server` bestätigt jeweils **19 Server** mit übereinstimmenden stabilen IDs.
Alle folgenden MCPs sind aktuell auf beiden Gateways registriert:

| MCP-Name | Bindung und Zustand | Ziel |
| --- | --- | --- |
| `dozzle` | NUC/Tailnet-Monitoring, gemeinsamer Bearer | lokal |
| `hamcp` | separates HA-Backend im Gateway-Netz; Zugriff auf LAN-HA | lokal |
| `home_assistant` | LAN-HA über Heim-Caddy, gemeinsamer HA-Token | lokal |
| `immich` | stdio, Heim-Immich und Gateway-Dateisystem; API-Key | lokal, Dateipfade vor Cutover prüfen |
| `comfyui` | stdio, GPU-Backend im LAN; mögliche Medien-/Dateipfade | lokal |
| `wangp` | HTTP auf AI Lab; Gallery-Transfers separat | lokal |
| `fetch` | stdio, Ziel-URL beliebig; private URLs bleiben netzabhängig | remote für Web; LAN-Verwendung vorher prüfen |
| `tavily` | stdio zu SaaS, bestehender API-Key | remote |
| `google_maps` | SaaS-HTTP, bestehender API-Key | remote |
| `todoist` | SaaS-HTTP, bestehender Token und Shopping-Tool-Allowlist | remote |
| `github` | SaaS-HTTP, bestehender Token | remote |
| `regfish` | SaaS-HTTP mit benutzerbezogenem OAuth | remote |
| `craft` | SaaS, persönliches OAuth/Grants | remote |
| `craft_family` | SaaS, separate Family-ID und Benutzerrechte | remote |
| `notion` | stdio zu SaaS, bestehende Authorization-Umgebung | remote |
| `diyfpv` | SaaS-Bearer; direkte Upstream-Proben zuvor 403 | remote-Ziel, Verfügbarkeit offen |
| `n8n` | stdio; Backend Dashserv, URL/Ingress weiter NUC-abhängig | remote, Übergangsabhängigkeit erhalten |
| `shopping` | HTTP zum selben NUC-Ingress/Dashserv-Backend, Bearer | remote, Übergangsabhängigkeit erhalten |
| `t3_code` | Ziel AI Lab/LAN, bestehendes per-user OAuth auf Dashserv | vorerst remote als bewusste Ausnahme |

Lokale Modellgruppen im Ziel: bestehende Qwen-Varianten, Embeddings,
Whisper/CrispASR und Qwen-TTS samt bisherigen `home-*`-Aliassen. Cloud-CPA-,
OpenRouter- und Z.ai-Routen gehören auf Dashserv. Aktuell sind die lokalen
Cloud-Routen, der Wildcard und die Fallbacks `home`/`home-fast`/`home-smart`
nach `home-remote` noch vorhanden. Insbesondere ist damit noch keine allgemeine
Offline- oder Datenschutzgarantie für alle lokalen HA-/Modellaufrufe hergestellt.

Die Entscheidung bleibt direkte native Doppelverbindung: Hermes unterstützt
sie im installierten Client, die realen Aufrufe sind oben belegt. LiteLLM
unterstützt laut [aktueller Referenz](https://docs.litellm.ai/docs/mcp_config_reference)
HTTP/SSE/stdio-Aggregation und Serverauswahl per Header/URL. Ein anderer Gateway
als HTTP-Upstream wäre eine weitere Auth-/Fehlergrenze; transparente Weitergabe
individueller OAuth-Sitzungen wird dadurch nicht zugesichert. Sie wurde weder
angenommen noch implementiert. Keine zusätzlichen Proxies oder Overlays.

Bei WAN-/Dashserv-Ausfall funktionieren bereits geprüfte lokale Hermes-Modelle
und lokale HA-Werkzeuge weiterhin im LAN, vorbehaltlich lokaler DNS-/GPU-Dienste.
Remote-Web/Cloudmodelle fallen aus. Der frühere isolierte Client-Fehlertest belegt
lokale HA-Funktion trotz ausgefallenem Remote-MCP, aber mit Discovery-Verzögerung.
Cloud-Hermes bleiben selbst WAN-abhängig. Remote-STT/TTS greifen derzeit weiter
über Dashserv auf die lokalen GPUs zu und dürfen noch nicht entfernt werden.

### Weshalb die globale Bereinigung noch nicht sicher ist

Eine read-only PostgreSQL-Abfrage mit fünf Sekunden Statement-Timeout meldete
für die letzten drei Stunden unter Alias `hermes`:

```text
gpt-6.1-sol-cpa | 100.82.91.51 | success | 29 | zuletzt 13:36:09 UTC
gpt-6.1-sol-cpa | 192.168.50.1 | success |  2 | zuletzt 13:45:50 UTC
```

Der Alias benennt den Key, nicht eindeutig einen Client. Die übersetzte
LAN-Quelladresse erlaubt keine eindeutige Zuordnung. Diese **frische erfolgreiche
Nutzung** verhindert derzeit die Entfernung lokaler Cloud-Routen/CPA. Die
separate Cron-Konfiguration, aktive Haupt-Hermes-Sitzungen, Pi und weitere
unzugeordnete Verbraucher müssen vor dem Cutover abgeschlossen werden.
Lokales Image-Generation-Routing, Cloud-Hermes-Speech, Sabines Immich-Dateipfade,
Haupt-Hermes-Toolverweise und T3-/OAuth-Verbraucher sind weitere Abnahmepunkte.
Lokaler CPA/keeper bleibt deshalb ausdrücklich erhalten. Es wurde kein
neues Fehlen von Logs als Nutzungsabschluss gewertet.

Aktuelle `docker stats`-Stichprobe: LiteLLM 786,4 MiB, PostgreSQL 185,3 MiB,
Redis 5,719 MiB, zusammen etwa 0,95 GiB; CPA 40,02 MiB und Keeper 24,82 MiB.
Die frühere Messung von 0,85 GiB ist kein aktueller Wert. Die belegte Einsparung
dieser Arbeiten bleibt der entfernte Open-WebUI-Verbraucher mit zuvor
501,9 MiB; für reine Routentrennung wird keine vergleichbare Einsparung behauptet.

### Dateien, Sicherungen und Rollback dieser Phase

Geändert: `group_vars/hetzner.yml`, `roles/hermes_docker/defaults/main.yml`,
`roles/hermes_docker/tasks/main.yml`. Neu: `pi-litellm.yml`,
`litellm-mcp-catalog.yml`, `roles/llm_tools/tasks/remote-catalog.yml`,
`roles/litellm_remote/files/reconcile-mcp-catalog.py`,
`tests/test_litellm_remote_catalog.py` und der bereinigte Bestandsnachweis.
Der neue per-agent-MCP-Override ergänzt die vorhandenen globalen Vorgaben;
andere Clients behalten ihre Definitionen. Kein vollständiger Hermes-/Gateway-
Deploy, kein Pull/Build, keine Credential-Rotation und kein DB-Restore.

Private Sicherungen auf Hetzner:

- `/var/backups/20261031-hermes-media-direct`: Originalkonfigurationen für
  Marian/Nele/Anna/Hausfee und unangetastete Sabine; ursprüngliche Container-/Image-IDs.
- `/home/daniel/.hermes/backups/20261031-litellm-dashboard-route`: Profil-Env,
  manuelle Konfiguration, Dashboard-Service und frühere PID. Keine Dateien daraus
  wurden zurückkopiert.
- Pi: privates `settings.before-litellm-remote-*.json` neben den vorhandenen
  Settings auf AI Lab. OAuth-Dateien wurden nicht angefasst.

Rollback der vier Client-Cutovers: vorher neue Einstellungen/aktive Jobs prüfen,
dann nur deren zwei MCP-Einträge aus der jeweiligen gesicherten Datei restaurieren
und jeweils den betroffenen Container neu starten. Bei vollständiger Rücknahme
die passenden per-agent-Hunks entfernen; keine ganzen gemischt geänderten Dateien
zurücksetzen. Pi-Rollback entfernt nur den neu hinzugefügten Provider, sofern er
noch nicht weiter angepasst wurde. Dashserv benötigt für den aktuellen
`changed=0`-Abgleich keinen Runtime-Rollback. Weder lokale noch entfernte
Datenbanken/OAuth-Stände dürfen aus alten Snapshots zurückgespielt werden.

Die Phase ist ein weiterer produktiver Zwischenstand, **kein vollständiger
Abschluss der Trennung**. Open-WebUI-DNS/Caddy/Pocket-ID-Metadaten sind ebenfalls
noch nicht bereinigt; sein Container bleibt entfernt und seine Daten bleiben erhalten.

Abschlusskontrolle gegen 13:58 UTC: beide LiteLLM-Readiness-Endpunkte HTTP 200,
Haupt-Hermes-Dashboard HTTP 200; Haupt-Hermes und Sabine jeweils ein aktiver
Agent, deshalb keine weiteren Client-Neustarts. Ein zweiter tatsächlicher
Pi-Apply ergab `ok=1 changed=0 failed=0`; der vorausgehende Check-Mode hatte
die Command-Task nur übersprungen und wurde nicht als Idempotenznachweis gewertet.


## Phase 6: produktive Standorttrennung und verbleibende Abschlussgrenze

Stand 31.10.2026, Abschlussprüfung nach den Gateway-Neustarts. Daniel hat die
vollständige Umstellung, parallele Subagenten und ausdrücklich auch Neustarts
aktiver Hermes-Agenten freigegeben. Drei Subagenten bearbeiteten getrennt
Gateway, lokale Clients und Cloud-Hermes. Unabhängige Router-/n8n-/Autoheal-
Änderungen wurden nicht zurückgesetzt oder breit ausgerollt.

### Ist und Ziel

| Bereich | Jetzt live | Noch offen |
| --- | --- | --- |
| Lokale Modelle | 15 Definitionen, 25 API-Namen inklusive Aliase; lokale Inferenz, Sprache und Embeddings | Keine Cloud-Modellroute mehr |
| Remote Modelle | 38 Definitionen, 36 API-Namen; Cloud und `home-remote` | Keine lokalen Sprach-Passthroughs mehr |
| Lokale MCP | `dozzle, hamcp, home_assistant, immich, comfyui, wangp` | Zusätzlich noch vier unten benannte Kompatibilitätseinträge |
| Remote MCP | `diyfpv, fetch, tavily, n8n, shopping, todoist, github, regfish, craft, craft_family, google_maps, notion, t3_code` | T3 bleibt wegen bestehender OAuth-Anbindung remote; sein Ziel liegt im LAN |
| Lokale Kompatibilität | `n8n, github, diyfpv, regfish` | Nach kontrolliertem Codex-Provider-Reconnect und echtem Remote-Aufruf entfernen |
| Remote HA-Backend | Gestoppt; bestehender Container/Image und private Sicherung erhalten | Kein zweites aktives HA-MCP-Backend |
| CPA/keeper lokal | Unverändert erhalten | Keine Freigabe zur Löschung aus bloß fehlender neuer Nutzung abgeleitet |
| OpenWebUI | Container bereits entfernt, Daten erhalten | Caddy/DNS/Pocket-ID-Metadaten verbleiben |

Der [neue bereinigte Live-Snapshot](litellm-segregation-inventory-2026-10-31-after.json)
enthält die exakten Modellnamen, Aliase, Endpunkte und Server-IDs. Der ältere
Snapshot bleibt als Vorher-Nachweis erhalten. Konfigurierte Definitionen,
sichtbare API-Namen und tatsächlich verwendete Routen werden nicht gleichgesetzt.
Beide Gateway-Datenbanken enthielten vor der Partitionierung keine zusätzlichen
Model-/MCP-Server-Tabelleneinträge; die Dateipartitionierung wurde deshalb nicht
durch versteckte DB-Katalogeinträge überlagert. OAuth-Datenbanken blieben erhalten.

### Clients und native Funktionsnachweise

- **Local Hermes / AI Lab:** lokal nur HA-MCP, remote Fetch/Tavily/Maps/Todoist/
  Shopping/DIYFPV; Cloud-Bildgenerierung remote. Echte native lokale Chat-, HA-,
  TTS- und STT-Aufrufe sowie Remote Fetch/Shopping erfolgreich. Ein neutrales
  Bild wurde über das native Plugin mit `gpt-image-2.5-flare` remote erzeugt,
  nur im Speicher geprüft und nicht gespeichert.
- **Fünf Docker-Hermes auf Hetzner:** Marian, Nele, Anna, Hausfee
  (`multipurpose`) und Sabine verwenden remote Chat/Bilder, direkt lokal
  Sprache. Alle fünf: tatsächliche Remote-Gemini-Antwort und lokales
  TTS→STT erfolgreich. Sabine zusätzlich native lokale HA-/Immich-Leseaufrufe
  und Remote Fetch erfolgreich. Immich-Downloadpfade liegen jetzt beim lokalen
  Gateway; ein vollständiger Download-/Archivierungsworkflow wurde nicht getestet.
- **Haupt-Hermes bare metal:** duale MCP-Verbindungen; lokale Dozzle/HA/Immich/
  ComfyUI/WanGP-Tools, remote SaaS. Persönliches direktes Craft bleibt erhalten.
  Drei persönliche Immich-/ComfyUI-Skillreferenzen wurden auf den neuen lokalen
  Toolpräfix umgestellt. Beide ursprünglichen Sprach-Credentialreferenzen
  `${VOICE_TOOLS_OPENAI_KEY}` bleiben erhalten; native Sprache erfolgreich.
  Remote MCP-Discovery nach Filterkorrektur: 195 Tools; lokale Discovery und
  tatsächlicher WanGP-Leseaufruf erfolgreich.
- **Persistierte Haupt-Hermes-Sitzungen:** Neun gespeicherte lokale Cloud-
  Provider-Overrides verursachten noch lokale Cloudaufrufe. Mit dem nativen
  SessionStore wurden ausschließlich deren `base_url` auf remote umgestellt,
  SQLite und JSON-Spiegel konsistent aktualisiert und Gateway/Dashboard um
  14:29:16 UTC neu gestartet. Anschließend null lokale Overrides; ein echter
  minimaler GPT-Aufruf über die native Auflösung einer gespeicherten Sitzung
  war remote erfolgreich. Eine bestehende direkte Z.ai-Konfiguration blieb
  unverändert. Keine Konversationsdaten oder Ziel-OAuth-Stände ersetzt.
- **Agentgateway:** die zwei Cloud-Routen verwenden remote LiteLLM; lokale
  `home-hermes`/`home-embed` bleiben lokal. Tatsächlicher Embedding-Aufruf
  über Agentgateway: HTTP 200, ein Vektor. Der Local-Hermes-Key erhält weiterhin
  HTTP 403 für Embeddings: bestehende Berechtigungsgrenze, keine Erweiterung.
  Agentgateway enthält keine weiteren aktiven MCP-Targets.
- **Codex/Claude:** nur Endpoint-URLs in `~/.codex/config.toml` und
  `~/.claude.json` geändert, Namen und Credentials erhalten. Vier vorhandene
  Client-Credentials: Remote GitHub-Leseaufruf erfolgreich, HA jeweils 403.
  Die laufende Codex-Verbindung verwendet jedoch weiterhin ihren alten Endpoint.
- **Pi:** Remote-Provider bereits ergänzt, Standard `openai-codex` erhalten.
  Remote-LiteLLM-OAuth wurde nicht kopiert oder neu angemeldet. Vorhandene
  gespeicherte Pi-Cloudsessions sind nicht als vollständig migriert nachgewiesen.

Todoist bleibt auf den sieben Shopping-Tools beschränkt; verbotene
`find-projects`-Aufrufe lieferten 403. Persönliches Craft und Familien-Craft
bleiben getrennt. Sabines explizite Remote-Auswahl schließt `craft_family`
nach HTTP 401 aus; Haupt-Hermes schließt `regfish` nach HTTP 401 aus, damit die
übrige Discovery funktioniert. **401 beweist keinen fehlenden Gruppengrant**:
die jeweilige vorgelagerte Benutzer-OAuth-Autorisierung bleibt ungeklärt.
Keine Grants aufgeweitet oder Anmeldungen zurückgesetzt. Eine echte T3-
Benutzeraktion wurde in dieser Abschlussphase nicht zusätzlich nachgewiesen.

### Warum vier lokale SaaS-Einträge noch bestehen

Eine echte GitHub-Abfrage aus dem aktuell laufenden Codex-Provider wurde um
14:22 UTC im lokalen Spend-Log als `daniel-coding-agents` nachgewiesen; remote
gab es keinen entsprechenden Eintrag. Auch nach dem Gateway-Cutover war dessen
GitHub-Leseaufruf erfolgreich. Das ist ein aktiver Verbraucher, kein Aliasverdacht.

Codex unterstützt offiziell `config/mcpServer/reload`, der installierte T3-
Adapter stellt diesen Aufruf jedoch nicht bereit. Die Methode fand sich nur
in generierten Protokollschemas; der laufende Provider verwendet private
T3-stdio-Verbindungen. Es wurde weder in diese Verbindung injiziert noch der
aktuelle Arbeitslauf durch einen Provider-Neustart abgebrochen.
[Offizielle App-Server-Dokumentation](https://learn.chatgpt.com/docs/app-server)

Abschlussfolge: kontrollierter Codex-Provider-Neustart mit Thread-Resume,
tatsächlicher MCP-Leseaufruf nachweislich auf remote, dann die vier Namen aus
`litellm_mcp_retained_servers` entfernen und ausschließlich den lokalen
MCP-Katalog mit expliziter Entfernungsliste abgleichen. Danach lokal nur sechs
LAN-MCP. Ein weiterer Chat-Turn allein garantiert keinen Reconnect.

### Prüfung, Grenzen und Ausfallverhalten

19 gezielte Unit-Tests bestanden:
`tests.test_litellm_model_sites`, `tests.test_litellm_mcp_sites`,
`tests.test_litellm_remote_catalog`, `tests.test_litellm_retire_ha`,
`tests.test_agentgateway_remote`.
`git diff --check` und `ansible-playbook setup.yml --syntax-check` bestanden;
Syntaxprüfung meldet lediglich bestehende fehlende Inventargruppen
`virtualhere`/`mic_satellites`. Schmale Reconciliations ergaben beim erneuten
Apply jeweils `changed=0`.

Negative echte Modellproben: lokal Cloud-Modell/OpenRouter-Wildcard/
`home-remote` jeweils HTTP 400; remote `home-hermes` ebenfalls nicht geroutet.
Native Clienttests wurden nach Gateway-Readiness durchgeführt; eine erste
502 während des angekündigten Neustarts wurde nach Readiness erfolgreich
wiederholt. Keine WAN-/Router-Unterbrechung zur Ausfallsimulation vorgenommen.

Bei WAN-/Dashserv-Ausfall bleiben die lokalen Gateway-Routen, Inferenz,
Sprache/Embeddings und erreichbare LAN-MCP bestehen; das garantiert keinen
vollständigen Offlinebetrieb eines cloudmodellabhängigen Hermes-Agenten.
Cloudmodelle/SaaS fallen dann aus, ohne lokalen Cloud-Fallback.
T3 remote sowie Shopping/n8n über den bestehenden NUC-Ingress hängen weiterhin
vom Heimnetz ab. Kein zweites Overlay oder zusätzlicher Proxy eingeführt.

OpenWebUI-Metadatenbereinigung würde den NUC-Pi-hole-Container wegen seiner
Compose-Environment-CNAMEs neu erstellen; dieser bedient auch DHCP. Der
Backupresolver 192.168.50.4 antwortete bei begrenzten DNS-Proben aus dem NUC
weder für den lokalen LiteLLM-Namen noch example.com. Deshalb keine DNS-
Unterbrechung und keine nicht beauftragte Netzwerkreparatur im Zuge dieses
Cutovers. Das ist verbleibende Metadatenpflege, keine aktive OpenWebUI-Last.

Gemessene freigegebene Last: Remote-HA-Backend zuvor **138,1 MiB**, früher
entferntes OpenWebUI **501,9 MiB**. Keine zusätzliche RAM-Ersparnis aus bloßer
Modellkatalogkürzung behauptet. CPA/keeper bleiben unangetastet.

### Eigentum und geänderte Implementierung

- Modellselektion: `filter_plugins/litellm_models.py`,
  `roles/llm_tools/templates/litellm_config.yaml.j2`,
  `roles/llm_tools/defaults/main.yml`, Standortvariablen
  `group_vars/homelab.yml` und `group_vars/dashserv.yml`.
- MCP-Selektion inklusive befristeter Retention:
  `filter_plugins/litellm_mcp.py`,
  `roles/litellm_remote/files/reconcile-mcp-catalog.py`.
  Der gemeinsame Definitionskatalog bleibt einzige Quelle; IDs und Auth-Felder
  werden standortbezogen erhalten, nicht aus einer fremden DB überschrieben.
- Schmale Playbooks: `litellm-local-models.yml`,
  `litellm-remote-models.yml`, `litellm-local-mcp-catalog.yml`,
  `litellm-mcp-catalog.yml`; zugehörige lokale Katalog-/Proxy-Reload-Tasks
  und Remote-Model-Site-/Reload-Tasks.
- HA-Duplikat: `roles/litellm_remote/tasks/retire-ha-mcp.yml`,
  `roles/litellm_remote/files/retire-ha-mcp.py`,
  Remote-DNS-Tasks und `dns.override.yml.j2`.
- Client-Quellen: `group_vars/ailab_ubuntus.yml`,
  `group_vars/hetzner.yml`; manuelle Haupt-Hermes-Konfiguration bleibt
  manuell und wurde nur mit gezielten nativen Settern angepasst.
- Tests: die fünf oben benannten Dateien. Keine umfassenden fremden
  Working-Tree-Diffs als eigene Änderungen ausgegeben oder zurückgesetzt.
  Separate Arbeits-Patches liegen unter
  `/tmp/cloud-docker-segregation-final.patch` und
  `/tmp/gateway-segregation-models.patch`; sie decken nicht alle früheren
  Phasen und manuellen Runtime-Änderungen ab.

### Sicherungen und Rollback

Private Sicherungen (keine Inhalte in Bericht/Repository):

| Ort | Sicherung |
| --- | --- |
| NUC vor Modellpartition | `/home/nuc/config/litellm/config.before-model-site-xyz1t331.yaml` |
| NUC vor MCP-Partition | `/home/nuc/config/litellm/config.before-mcp-catalog-xtt_4f2b.yaml` |
| Dashserv vor Modellpartition | `/opt/litellm-remote/config.before-model-site-phya3jsi.yaml` |
| Dashserv vor MCP-Partition | `/opt/litellm-remote/config.before-mcp-catalog-3x09tcw_.yaml` |
| Dashserv HA Compose/DNS | `/var/backups/20261031-remote-ha-mcp-retired-9zmhu3hf` |
| Hetzner Docker-Hermes | `/var/backups/20261031-cloud-hermes-segregation-final` |
| Haupt-Hermes Config/Env/Skills | `~/.hermes/backups/20261031-segregation-final/` |
| Haupt-Hermes vor Sessionmigration | `~/.hermes/backups/20261031-session-cloud-route-final/` |
| Local-Hermes im Container | `/opt/data/backups/20261031-local-segregation-final/config.yaml` |
| Codex/Claude auf AI Lab | `~/.codex/backups/20261031-litellm-client-segregation/` |

Rollback immer gegen den inzwischen aktuellen Zustand prüfen und nur passende
Modell-/MCP-/Client-Abschnitte zurücknehmen. Eine komplette alte Gateway-Datei
würde unter Umständen auch eine bereits akzeptierte andere Phase zurücknehmen.
Danach ausschließlich den betroffenen Proxy/Client mit vorhandenem Image neu
starten; keine Pulls/Builds. HA-Rollback zusätzlich gesicherte Compose/DNS-
Änderungen zurücknehmen und erhaltenen Container starten. Sessionrollback
nicht durch Rückspielen einer inzwischen veralteten ganzen Gesprächsdatenbank;
gezielte native Rücknahme der betroffenen Provider-Overrides bevorzugen.

Keine lokale/remote OAuth- oder Gateway-DB-Rückspielung, keine Schlüsselrotation.
Der historische Remote-Snapshot-Importer erzeugt noch die alte Gesamtstruktur:
nach einem künftig ausdrücklich autorisierten Import müssen die Standort-
Reconciliations erneut ausgeführt werden. In diesem Lauf erfolgte kein Import.

## Abschlussnachtrag: gefahrlos mögliche Restarbeiten

Daniel stellte öffentliche Regfish-DNS-/Split-DNS-/Reverse-Proxy-Änderungen
zurück. Keine Änderungen an diesen Flächen und keine OpenWebUI-Metadaten-
Bereinigung mit DNS-Neustart.

Aktuelle Clienttests nach T3-Neustart: echtes Codex GitHub `get_me` erfolgreich;
Codex n8n `n8n_health_check` erfolgreich (`success=true`, `status=ok`). Codex
konfiguriert den Remote-Endpoint. Deshalb ausschließlich `github` und `n8n`
aus der lokalen Retention entfernt; Check-Mode zeigte genau diese zwei
Entfernungen und keine anderen Feldänderungen. Apply mit privater Sicherung
`/home/nuc/config/litellm/config.before-mcp-catalog-wir_ysgg.yaml`, ausschließlich
lokaler Proxy-Neustart, bestehendes Image und verifizierter Config-Mount.

Weitere Remote-Discovery mit dem tatsächlichen Codex-Credential:
DIYFPV HTTP 502, Regfish HTTP 401. Beide Einträge vorerst lokal erhalten;
das ist kein Nachweis, dass sie lokal funktionieren, sondern verhindert eine
ungeprüfte Entfernung. Lokales T3 mit tatsächlichem Haupt-Hermes-Key weiter
HTTP 401 bei gezielter Tool-Discovery; Remote-T3/Clientroute bleibt bestehen.
Keine OAuth-Grants kopiert, gelöscht oder erweitert.

CPA und keeper laufen unverändert. Frühere Agentgateway-Migration schließt
nicht automatisch alle unbekannten direkten Verbraucher. Keine Abschaltung
auf Basis fehlender aktueller LiteLLM-Aufrufe. Acht MCP-Selektions-/Reconcile-
Tests bestanden, `git diff --check` sauber. Zuletzt geändert: ausschließlich
Retention/Entfernungsliste in `group_vars/homelab.yml` und dieser Bericht.
Rollback: nur die beiden entfernten MCP-Abschnitte aus der privaten Sicherung
in die aktuelle Konfiguration übernehmen und lokalen Proxy neu starten;
entsprechende Retention in der Quelle zurücknehmen. Keine DB-Rückspielung.

Abschlussprüfung dieses Nachtrags: lokale Readiness wieder erfolgreich;
anschließender Check-Mode `changed=0`. Echter Haupt-Hermes-Leseaufruf lokal
`hamcp/ha_get_overview` HTTP 200, `isError=false`; Ausgabe auf Erfolg begrenzt.
Remote Codex GitHub nach dem lokalen Neustart erneut erfolgreich.


## Nachtrag: Dashserv-Ingress und n8n-DNS, 2026-10-31

Der vorhandene `litellm-remote-caddy-1` wurde ohne Imagewechsel, Pull oder Build
wiederverwendet. `services.yml` besitzt die Zuordnung über `proxy_host`; das
Remote-Caddytemplate selektiert diese Dienste. LiteLLM behält den internen
Upstream `proxy:4000` und eine Prüfung der tatsächlichen TCP-Quelladresse.
Nur Caddy wurde neu erstellt; OAuth, Datenbanken und n8n-State blieben erhalten.
Das neue `dashserv-ingress.yml` führt ausschließlich diesen begrenzten Ablauf
mit Backup und vorheriger Caddyvalidierung aus, niemals den Snapshot-Restore.

Gemessene Endpunkte:

- Externer Hetzner über öffentliche Dashserv-IP, korrektes SNI/Host: n8n
  Readiness und UI HTTP 200; Remote-LiteLLM HTTP 403, auch mit gefälschtem
  `X-Forwarded-For`. Tailnet-LiteLLM HTTP 200.
- Öffentliches Caddy-Adminport 2019 nicht erreichbar. Veröffentlicht sind nur
  TCP443 auf öffentlicher IP und Tailnet-IP, kein Port80/2019/UDP443.
- Regfish wurde ausschließlich für n8n geändert: explizite Entfernung des alten
  CNAME, danach A auf Dashserv mit TTL300. API-Rückprüfung konvergent;
  unabhängige DNS-Abfrage bei 1.1.1.1 liefert die öffentliche Dashserv-IP.
  `n8n-dns-cutover.yml` bildet diese zwei bewusst getrennten Phasen ab.
- NUC-Pi-hole antwortet jetzt mit n8n CNAME auf `dashserv-m-1.lan` und dessen
  Tailnet-IP. Nur dieser eine vorhandene Container-Env-Eintrag wurde geändert;
  Image-ID und sämtliche übrigen Containerparameter bleiben erhalten.
  `scripts/pihole_n8n_dns.py` besitzt einen trockenen Plan und `--apply`.
- Normaler Hostname vom LAN: Readiness HTTP200 über Dashserv-Tailnet-IP.
  Echte `shopping_snapshot`-Aufrufe vom NUC und Dashserv erfolgreich;
  Inhalte wurden nicht ausgegeben. Das ist ein funktionaler Backendnachweis,
  keine neue Prüfung von LiteLLM-Benutzer-/Teamgrenzen.
- Alter NUC-Caddy-Pfad antwortet weiterhin HTTP200 und bleibt während
  DNS-/Clientcache-Übergang erhalten. Vorheriger öffentlicher CNAME hatte TTL600.
- Backup-Pi `192.168.50.4`: DNS und SSH mit begrenzten Timeouts nicht erreichbar;
  keine Netzwerkreparatur oder Änderung dieses Hosts vorgenommen.

Restbindung: n8n `HostConfig.Dns` und `/etc/resolv.conf` zeigen weiterhin den
NUC-Tailnet-Resolver. Namensauflösung von `api.todoist.com` ist momentan positiv.
Eine separate, begrenzte Resolverumstellung ist erforderlich, bevor Heimnetz-
Unabhängigkeit behauptet werden kann.

Bedarf öffentlicher Erreichbarkeit: read-only SQLite-Metadaten zeigten fünf
aktive Workflows. Nur MCP ist als eingehender Trigger registriert (GET, POST,
DELETE); andere aktive Trigger sind interne Unterworkflow- und Fehlertrigger.
Telegram ist nur ausgehend. Google-OAuth-Credentials existieren; deren
Browser-Rückleitung setzt Erreichbarkeit vom Browser voraus, nicht zwingend
öffentlichen Ingress. Keine aktiven externen Provider-Webhooks nachgewiesen.
Nichtregistrierte externe Verbraucher sind damit nicht ausgeschlossen.

Rollback:

- Dashserv `/var/backups/dashserv-ingress-nmdcosjh`: ursprüngliche Compose-,
  Caddy- und Firewalldateien privat. Zurückkopieren, Firewallskript ausführen,
  ausschließlich Caddy mit `--no-deps --force-recreate --pull never --no-build`
  neu erstellen. Keine DB-Wiederherstellung.
- NUC `/var/backups/pihole-n8n-dns-20261031T174128Z`: privates Containerinspect
  und Pi-hole-Konfiguration. Vorheriger Container bleibt gestoppt als
  `pihole-before-n8n-20261031t174128z`; bei Rücknahme neuen Container stoppen/
  entfernen, vorherigen in `pihole` umbenennen und starten. Alte Env stellt den
  alten DNS-Eintrag wieder her; keine Images herunterladen.
- DNS-Rollback muss explizit den neuen n8n-A-Eintrag entfernen und den vorherigen
  CNAME auf das Home-DDNS-Ziel (TTL600) wiederherstellen. Nicht die ganze Zone
  anwenden. NUC-Kompatibilitätsroute bleibt dafür erhalten.

Admin-Fallback (separat durch Hauptagent geprüft): `/fallback/login` HTTP200,
Login mit bestehendem Admin-/Masterkey HTTP303 und Token-Cookie, Master-API
HTTP200. Kein `UI_PASSWORD` gesetzt; relevante Disable-Flags false. Pocket-ID-
Ausfall verhindert damit nicht diese lokale Gateway-Administration.


Empfohlenes nächstes Ziel, noch nicht umgesetzt: n8n `public: false`, interne
DNS-Zuordnung unverändert auf Dashserv-Tailnet; öffentliche DNS-Antwort analog
zu Remote-LiteLLM ebenfalls auf Tailnet-IP (oder nach überprüften Client-DNS-
Voraussetzungen öffentlicher Record entfernt). Danach n8n-Caddy mit derselben
Tailnet-Quelladressgrenze absichern. Öffentliche Caddy-Portpublikation und die
zugehörige Firewallausnahme erst entfernen, wenn kein anderer dortiger Dienst
öffentlichen Ingress benötigt. Für aktuell beide katalogisierten Dienste ist
kein solcher Bedarf nachgewiesen. Daniels Nachfrage ist keine unmittelbare
Beauftragung dieser Rücknahme; deshalb bleibt der geprüfte Zwischenstand bis
zur Entscheidung erhalten.


Offene zusätzliche Validierung: Ein nachgelagerter Aufruf von
`shopping-shopping_snapshot` durch den Remote-LiteLLM-Gateway mit bestehendem
Masterkey lieferte `isError`. Die beiden direkten authentifizierten n8n-
Shopping-Leseaufrufe waren erfolgreich. Ursache des Gatewayfehlers ist noch
nicht geklärt; deshalb keinen erfolgreichen Ende-zu-Ende-Nachweis über den
Remote-Gateway aus den direkten Backendtests ableiten. Es wurden deswegen keine
weiteren Konfigurationen, Berechtigungen oder OAuth-Zustände geändert.


## Abschließender n8n-Schritt: nur Tailnet, lokaler Cloud-Resolver

Nach Daniels ausdrücklichem Go wurden die zuvor dokumentierten Änderungen
angewendet. `services.n8n.public` ist false; der öffentliche Regfish-A-Record
zeigt wie Remote-LiteLLM auf die Tailnet-IP, TTL300. Der begrenzte Regfish-Plan
enthielt genau einen PATCH des n8n-A-Records. Caddy veröffentlicht TCP443 nur
noch auf der Tailnet-Adresse. Die öffentliche Docker-Firewallausnahme wurde
entfernt, alle sonstigen Regeln beibehalten. Externe Hetzner-Proben mit
korrektem Host/SNI gegen die öffentliche VPS-IP laufen für beide Dienste in
einen Verbindungstimeout; normale Tailnet-URLs antworten HTTP200.

Die erhaltene NUC-Kompatibilitätsroute wurde ebenfalls auf `internal_only`
beschränkt, ohne andere Caddy-VHosts zu rendern oder zu verändern.
`n8n-compat-ingress.yml` validiert den isolierten Patch und lädt Caddy neu.
Damit bleibt der alte LAN/Tailnet-Zugriff während Cacheübergängen möglich,
aber keine absichtlich öffentliche n8n-Ausnahme auf dem NUC.

n8n verwendet nun `172.30.80.1`, den bereits vorhandenen Dashserv-dnsmasq.
Nur DNS UDP/TCP53 von Docker-default-bridge `172.17.0.0/16` zu diesem Resolver
wurde zusätzlich freigegeben. Die Netzwerkgröße folgt den dynamischen
Containeradressen; es ist keine allgemeine Netzwerkfreigabe.
`split_dns_local_services` erzeugt n8n-/Remote-LiteLLM-Hostrecords aus dem
zentralen Servicekatalog. Öffentliche Provider nutzen die schon vorhandenen
öffentlichen Resolver. Zusätzlich gibt es eine spezifische öffentliche
n8n-Zonenroute analog zur bisherigen Remote-LiteLLM-Ausnahme. Andere bewusst
lokale Zonen dürfen weiterhin den NUC benötigen; die getesteten n8n-Cloudpfade
benötigen ihn nicht. Kein zweiter Resolver, Proxy oder Overlay wurde angelegt.

`dashserv-n8n-dns.yml` überprüfte vor dem Neustart die DNS-Erreichbarkeit aus
dem bestehenden n8n-Netz, erstellte ein vollständiges konsistentes Backup und
startete ausschließlich n8n mit derselben Image-ID neu. Vergleich des alten
und neuen Containerinspect: Image, Environment, Bind-Mounts und Portpublikation
identisch; einzig abweichendes HostConfig-Feld ist `Dns`. Danach bestätigten
Container-`resolv.conf` und echte Namensauflösung die neue Route. Readiness
über normalen Hostnamen sowie direkte authentifizierte `shopping_snapshot`-
Aufrufe vom LAN und Dashserv sind erfolgreich; Inhalte bleiben unterdrückt.

Der vorher offene Gatewayfehler wurde auf einen Timeout eingegrenzt:
LiteLLM-Proxycontainer konnte n8n-Backend5678 erreichen, aber nicht HTTPS443
über die Host-Tailnet-Adresse auf derselben Dockerbridge. Caddy bekommt daher
für seine eigenen katalogisierten Dienste Docker-Netzwerkaliases. Interne
Gatewayzugriffe verwenden so den bestehenden Caddy direkt mit unverändertem
TLS-Hostnamen; dessen private Quelladressgrenze umfasst auch das vorhandene
LiteLLM-Dockernetz. Es wurden keine allgemeinen Firewallregeln geöffnet.

Neue Wiederherstellungspunkte:

- Vollständiges n8n-Backup mit Datenbankprüfung:
  `/var/backups/n8n/20261031T185702Z.tar.gz`.
- DNS-Containerrollback:
  `/var/backups/n8n-dns-20261031T185703Z`, vorheriger gestoppter Container
  `n8n-before-dns-20261031t185703z`. Für DNS-Rollback aktuellen Container
  stoppen/entfernen, alten umbenennen/starten. Keine DB-Kopie zurückspielen.
- Ingress vor Tailnet-Beschränkung:
  `/var/backups/dashserv-ingress-9h28gdcy`.
  Der spätere `/var/backups/dashserv-ingress-4qw2gfpr` enthält bereits den
  Tailnet-only-Zustand vor den Docker-DNS-Aliases.
- NUC-Caddy: `/var/backups/n8n-compat-20261031T185657Z`.
- Resolver: Ansible `backup: true` sichert die vorherige
  `/etc/dnsmasq-split.conf`; UFW-Änderung besteht ausschließlich aus den zwei
  DNS-Regeln. Bei Rücknahme nur diese Regeln entfernen und alte Resolverdatei
  wiederherstellen; keine globalen Firewall-/DNS-Resets.

Repo-Eigentümer der Änderung: `group_vars/all/services.yml`,
`group_vars/all/internal_dns.yml`, `group_vars/dashserv.yml`, bestehende
`split_dns`-Rolle mit neuem `tasks/config_only.yml`, Remote-Caddytemplate,
`dashserv-ingress.yml`, `dashserv-n8n-dns.yml`, `n8n-compat-ingress.yml` und
`scripts/n8n_dns_update.py`. Keine Image-Upgrades, OAuth-/Credentialrotation,
DB-Wiederherstellung oder Routeränderung.


Abschließender Gatewaynachweis nach der DNS-Alias-Korrektur:
Proxycontainer löst n8n auf Caddy `172.30.80.3` auf; HTTPS-Readiness HTTP200.
Selektives `tools/list` über Remote-LiteLLM liefert `shopping-shopping_apply`
und `shopping-shopping_snapshot`; der tatsächliche ausschließlich lesende
`shopping-shopping_snapshot`-Aufruf ist erfolgreich. Dieser Test verwendete
den bestehenden Masterkey und bestätigt Routing/Backendauthentifizierung,
keine erneute Prüfung von Benutzer-/Team-Allowlistgrenzen. Damit ist der
weiter oben vermerkte Gateway-Timeout für diesen geprüften Pfad behoben.
Es wurden keine Schreibtools aufgerufen.
