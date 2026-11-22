# Hermes Local: historische Shopping-Latenz, 12.11.2026

**Reine Listenabfragen schneller/langsamer gegenüber Strata: nicht belegt.
Ausgeführte Hinzufüge-Anfragen waren mit HyperQwen in dieser kleinen Stichprobe
schneller. Kein kausaler A/B-Nachweis.**

Nur lesend untersucht: keine Modellanfrage, Modellumschaltung, Einkaufslistenaktion,
Neustarts, Deployments, Installationen, Wartung oder Thread-Mutationen. Maintenance
HARD HOLD blieb bestehen. Keine Git-Operationen außer Status/Diff-Lesen. Einzige
erzeugte Dateien: dieser Bericht, observations.csv, calculate.py. Concurrent Work
blieb unangetastet.

## Zielclient und Backendzuordnung

Live: ailab-ubuntu / 192.168.50.10, Container hermes-local, Daten unter
/opt/hermes-agents/local/data. Hauptmodell home-hermes, LiteLLM-Key-Alias
hermes-ailab-local, Team hermes-ailab. HA/API-Port laut Fleet-Konfiguration 8642,
API-Modellname hermes-local. Nur api_server und desktop dieser Instanz ausgewertet;
keine Hetzner-, Cron-, Subagenten-, Coding- oder Qualifikationssitzungen.

LiteLLM-Spendlogs nennen als konkretes ausgewähltes Modell zuerst
openai/Qwen3.8-Flash-Next-IQ3_XXS-Strata, später
openai/Qwen3.8-27B-Instruct-AutoRound-vLLM; Backendbasis jeweils
http://ailab-ubuntu.lan:9292/v1. Der öffentliche 27B-Name blieb nach HyperQwen erhalten.
Letzter Strata-Aufruf der Modellgruppe: 08.11. 06:38:45.666 UTC; erster 27B-Aufruf:
08.11. 11:34:54.859 UTC. Dies begrenzt das beobachtete Umschaltintervall, belegt
keine sekundengenaue Aliasänderung.

HyperQwen-Container live mit Image kirelabs/hyperqwen:6ab9bd0,
erstellt/gestartet am 08.11. 23:09:17.929/.965 UTC. Migrationsannahme laut
../migration-2026-11-08/accepted.json: 23:22:42.688 UTC.
final-backend-proof.json belegt normalen Route-Zähleranstieg und Produktionsmounts.
Nur spätere 27B-Aufrufe werden hier HyperQwen zugeordnet. Die frühere Qualifikation
in ../2026-11-08/report.md verglich Frozenlock/vLLM dense27B mit HyperQwen,
**nicht Flash-Next-MoE-Strata**.

Zuordnung somit über konkretes Gateway-Modell, Clientfilter, Zeitabgleich und
Container-/Migrationsbelege, nicht allein home-hermes. Historische Engine-Hashes
pro Request fehlen. Response.model wird auf home-hermes zurückgeschrieben und
ist kein unabhängiger Identitätsbeleg.

## Beobachtungen

Sekunden ab gespeichertem User-Eingang bis finalem Assistant-Eintrag; serverseitige
E2E, nicht Mikrofon bis Lautsprecher. Alle Zeiten UTC. Exakte Message-/Session-/
Gateway-Request-IDs, pro LLM-Aufruf Zeiten/Tokens und pro Tool-Runde Spannen im CSV.

| Start UTC | Session | Kategorie | Backend | E2E s | LLM-Wartezeit s | LLM-Aufrufe | Tool-Runden |
|---|---|---|---|---:|---:|---:|---:|
| 19.10. 04:45:31 | api-55239cfe5586f571 | Add-Wunsch, Snapshot ohne Apply | Strata | 80.148 | 75.229 | 3 | 2 |
| 19.10. 04:47:16 | api-9ad0c06c69a824fc | Update | Strata | 69.532 | 59.101 | 4 | 3 |
| 20.10. 16:50:31 | api-d2260d45fde0c4b5 | Add-Wunsch, Snapshot ohne Apply | Strata | 57.902 | 52.661 | 3 | 2 |
| 06.11. 20:39:30 | api-839494757132f81d | Add | Strata | 91.274 | 76.550 | 4 | 3 |
| 09.11. 07:41:35 | 20261109_074135_6929b0 | Liste lesen, Desktop | HyperQwen | 67.777 | 31.200 | 5 | 4 |
| 10.11. 16:32:24 | api-d50a2de09192d236 | Add | HyperQwen | 29.560 | 12.828 | 3 | 2 |
| 11.11. 05:54:24 | api-cf8a9e69eeb18df8 | Add | HyperQwen | 26.567 | 10.376 | 5 | 4 |
| 12.11. 11:43:19 | api-3892a601dd9de750 | Add-Wunsch, kein Tool | HyperQwen | 3.625 | siehe CSV | 1 | 0 |
| 12.11. 11:43:31 | api-3ee20cc63d57579c | Add | HyperQwen | 23.089 | 7.206 | 4 | 3 |
| 12.11. 12:27:47 | api-2aa9041d2ee50326 | Add | HyperQwen | 26.143 | 10.174 | 5 | 4 |

3.625 s ohne Tool sind keine erfolgreiche Einkaufslistenänderung. Die beiden
älteren Strata-Snapshots gehörten ebenfalls zu Änderungswünschen, mit Rückfrage/
bereits-vorhanden-Kontext; keine reinen Listenabfragen. Historische Schreibvorgänge
wurden nur gelesen, niemals wiederholt. Kein Complete-Beispiel im Zeitraum.

- Enges Fenster 05.–12.11.: 1 Strata-Add, 4 HyperQwen-Adds, 1 HyperQwen-Listenlesen
  plus der No-Tool-Turn. Einmalig bis 17.10. erweitert: 3 weitere Strata-Beobachtungen,
  aber keine reine Listenabfrage.
- HyperQwen-Add N=4, Median **26.355 s**, Bereich **23.089–29.560 s**.
- Strata-Add N=1, **91.274 s**, kein belastbarer Median/Perzentil.
- Reines Lesen: Strata N=0, HyperQwen N=1, **67.777 s**.
- p90 bei N<10, Median bei N<3 unterdrückt.

## Vergleichbarkeit und Zeitanteile

Gleiche Add-Familie (Snapshot + Apply), gleiche API-Quelle, bei beiden Backends
tatsächlich Reasoning gespeichert. Mit gleicher Rundenzahl (3 Tool-Runden /
4 LLM-Aufrufe) bleiben 91.274 s Strata gegen 23.089 s HyperQwen, jeweils N=1.
HyperQwen insgesamt 2–4 Tool-Runden / 3–5 LLM-Aufrufe.

Kein exaktes Token-/Kontext-Matching: Strata-Add erster Prompt 16847, maximal 21795,
Output-Summe 1037 Tokens; HyperQwen-Adds erster Prompt 13164–13417, maximal
17253–18619, Output-Summe 428–712. Kleinere Kontexte und kürzere Antworten können
mitwirken; auch Tokenizer/Architektur unterscheiden sich. Keine identische
Task-und-Token-Kohorte vorhanden.

Strata-Add: 76.550 s summierte Gateway-LLM-Zeit, 13.850 s Shopping-Tool-Spannen.
HyperQwen-Adds: 7.206–12.828 s Gateway-LLM-Zeit, 15.506–16.395 s Shopping-Spannen.
Tools wurden in diesen Beispielen nicht schneller. Tool-Spanne = Assistant-
Toolaufruf bis Resultat einschließlich Dispatch/Transport, keine isolierte
Todoist-Serverzeit; parallele Resultate einmal bis letztem Resultat gezählt.
Einzelnachweise in CSV-Spalte tool_spans.

Das einzige HyperQwen-Listenlesen enthält ein zusätzliches Terminal-Tool mit
29.204 s. Desktop-Kontext enthält einen Audio/Voice/Transkript-Marker; das beweist
keinen Sprachtransport. API-Eingänge sind bereits Text; vorgelagerte HA-STT unbekannt.
Deshalb keine vergleichbaren Text-/Voice-Kohorten.

Alle zugeordneten Gateway-Aufrufe: success, attempted_retries=0,
attempted_fallbacks=0. In den eng abgefragten November-Add-Intervallen keine
Home-Hermes-Zeilen in LiteLLM_ErrorLogs. Das schließt fachliche Fehler,
Client-Retries oder unaufgezeichnete Fehler nicht aus.

Kalt-/Warmstart, Prefix-Cache-Hits und Queuezeit nicht einzeln quantifiziert.
Neue Session bedeutet keinen kalten Modellcache. LLM-Zeit enthält Prefill/Decode/
etwaige Queuezeit. completionStartTime im CSV als llm_spans.first konserviert;
mangels abgesicherter Streaming-/Bridge-Semantik keine behauptete TTFT, Prefill-
oder Decode-Messung. STT, TTS, Telegram/HA-Zustellung und Zeit vor Hermes-Eingang
separat **unbekannt**.

## Evidenz, Wiederholung, konkreter Datenblocker

- Hermes: ailab-ubuntu:/opt/hermes-agents/local/data/state.db, sessions/messages;
  mode=ro, query_only=ON, Lesetransaktion. Live-WAL korrekt über SQLite mitgelesen,
  keine unsichere Kopie nur der Hauptdatei.
- LiteLLM: ailab-ubuntu:litellm-postgres, Datenbank litellm, LiteLLM_SpendLogs und
  eng LiteLLM_ErrorLogs; BEGIN READ ONLY, 10-s-Statementlimit. Beobachtete Spend-
  Retention 12.10.2026 23:14:47.355 bis 12.11.2026 12:31:14.760 UTC, 12242 Zeilen.
- Sanierter Logabgleich: logs/agent.log.1 am 06.11. 20:39:30.666 bis Response-Ende
  20:41:02.000; logs/agent.log am 12.11. 12:27:47.204 bis 12:28:13.369.
  DB-Spannen stimmen bis auf Persistenz-/Abschlussmillisekunden überein.
- Auswahl: tatsächliche Shopping/Todoist-Resultate 17.10.–12.11. dieser Client-
  Quellen plus direkt benachbarter No-Tool-Turn. Keine vollständige semantische
  Inventur aller jemals gespeicherten Turns. Gateway-Matching über exakten Client,
  Modellgruppe und enges Turn-Zeitfenster; Gateway-Session-ID unterscheidet sich
  von Hermes-ID. Zahl der LLM-Aufrufe entspricht jeweils Tool-Runden + Finalaufruf.
- Konkrete Lücke: historische reine Strata-Listenabfragen im begrenzten Zeitraum,
  passende Tokenmengen und sauber markierte Sprach-/Cache-Zustände fehlen.
  Daher Ende der Untersuchung. Ein aktueller Smoke würde die fehlende historische
  Gegenprobe nicht ersetzen und wurde nicht ausgeführt.

Lokale Nachrechnung ohne Hostzugriff:
python3 experiments/hyperqwen/shopping-latency-2026-11-12/calculate.py

Mit --collect erfolgt dieselbe begrenzte lesende Extraktion. Sanierung vor
SSH-Ausgabe: keine Items, persönlichen Inhalte, Toolargumente oder Schlüssel.
Snapshot-Assertions prüfen Anzahl/Eindeutigkeit und Add-Median; bei später neu
hinzugekommenen Daten ist ein Collect neu zu beurteilen. Collect und lokale
Nachrechnung wiederholt, Zahlen identisch.

## Follow-up: aktiver Shopping-Pfad und konkreter Engpass

**Hermes Local verwendet bereits die optimierten Snapshot-/Apply-Tools, die
weiterhin n8n-Workflows sind. Hauptengpass der heutigen Lesemessung ist DNS im
Hermes-Container, nicht die Todoist- oder Shopping-Logik. Keine Produktionsänderung.**
Die zusätzlichen Probe-/Evidenzdateien in diesem Verzeichnis gehören zu diesem
explizit autorisierten Follow-up; die ursprüngliche Drei-Dateien-Angabe oben
beschreibt den Abschluss der historischen Untersuchung.

### Tatsächlicher Pfad

1. Exakte vorher beobachtete Sessions, z.B. api-839494757132f81d,
   api-d50a2de09192d236, api-cf8a9e69eeb18df8, api-3ee20cc63d57579c und
   api-2aa9041d2ee50326, verwendeten
   mcp__litellm_remote__shopping_shopping_snapshot / shopping_shopping_apply.
   Einzelnachweise und Tool-Spannen im vorhandenen observations.csv; kein neues
   historisches Volltextaudit.
2. Aktuelle Local-Konfiguration: MCP litellm_remote unter
   https://litellm-remote.kirelabs.org/mcp/, selektierte Server
   fetch,tavily,google_maps,todoist,shopping,diyfpv. Das echte Local-Token entdeckt
   shopping-shopping_snapshot und shopping-shopping_apply sowie die offiziellen
   Todoist-Werkzeuge. Discovery ist keine vollständige ACL-Denial-Prüfung.
3. Aktiver read-only Skill auf AI Lab:
   /home/daniel/projects/agent-skills/skills/family/einkaufsliste/SKILL.md,
   Version 4.0.2, im Container /skills/family/einkaufsliste/SKILL.md.
   Er bevorzugt genau Snapshot/Apply, verlangt vollständige Daten aller Zuständigen
   und interne exakte Readback-Verifikation. Offizieller Todoist-MCP ist Fallback
   für nicht unterstützte Sonderfälle, kein anderer Datenbestand. Keine Skilländerung.
4. Remote-LiteLLM Shopping-Katalog:
   /opt/litellm-remote/config.yaml auf Dashserv →
   https://n8n.kirelabs.org/mcp/shopping-experiment. HTTPS-Eingang weiterhin
   NUC-Caddy, n8n selbst auf Dashserv 100.121.44.75:5678.
5. Veröffentlichter n8n-MCP-Workflow iwne0jSsKHaOLMj0 verbindet nur
   shopping_snapshot → DvIUXUvO0fGnXseG und shopping_apply → woGpVPKNAKntvUJY.
   Mit nativen n8n-MCP-Leseoperationen ausdrücklich mode=active geprüft.
   Aktive Versions-IDs in backend-evidence.json. Die alten Workflows Einkaufsliste,
   Übersicht, Cleanup und Sektionen sind inaktiv und nicht dieser MCP-Pfad.
6. Snapshot liest sequenziell GET https://api.todoist.com/api/v1/tasks und
   /sections, jeweils project_id=6Jhc7FCRmrMQPgW7, limit=100, Cursor-Pagination
   bis Ende (maximal 100 Requests), Timeout 15 s. Kein Assignee-Filter: alle
   zugewiesenen Benutzer bleiben enthalten. complete wird aus beiden letzten
   Cursor-Antworten gebildet. Ausgabe enthält Beschreibungen, Sektionen und
   Komplexitätsmerkmale, keine LLM-Arbeit innerhalb des Workflows.
7. Apply: Projekt-Lock → frischer Snapshot → reine Planung → Todoist-Sync-Batch
   → frischer Snapshot → exakte Verifikation. Merge prüft erhaltene Beschreibung
   vor dem Schließen der Duplikate und liest danach erneut. Idempotente UUIDs,
   Expected-State-Konflikte und Variantenprüfung bleiben unverändert.

Alle im aktuellen n8n-Bestand gefundenen Snapshot-Referenzen: MCP-Tool sowie
Apply-Knoten Read current, Read after first und Read after merge. Eine Snapshot-
Änderung träfe damit sämtliche regulären Schreib-/Merge-Readbacks. Gateway-Server
ist capability shopping zugeordnet; zentrale Empfängergruppen household_agents
und local_assistant, außerdem bestehende Teamprojektionen. Keine ACL geändert.
Bring/HA sind nicht beteiligt. Shop-Produktname/Menge/Beschreibung bleiben nach
bestehender Vertragslogik erhalten; keine neue Normalisierung oder Caches.

### Messungen vom 12.11.2026, nur lesend

| Messpfad | N | Median s | Bereich s |
|---|---:|---:|---:|
| Hermes-Container → echter Remote-Gateway → Snapshot, erste Serie | 3 | 6.706 | 4.928–6.940 |
| Derselbe Pfad unverändert, Wiederholung | 3 | 5.369 | 4.946–6.273 |
| Derselbe Pfad, nur Test-Header x-mcp-servers=shopping | 3 | 5.202 | 5.013–6.070 |
| Derselbe Pfad, DNS einmal vor Messung aufgelöst, nur Probeprozess | 3 | 0.799 | 0.791–0.946 |
| Dashserv → öffentlicher n8n-MCP-Endpunkt, ohne Gateway | 3 | 0.717 | 0.589–0.751 |
| Dashserv → direkter Tailnet-n8n-Endpunkt | 3 | 1.064 | 0.724–1.850 |

Jeder Snapshot complete=true, korrektes Projekt. Die letzte Diagnose verwendet
unveränderte URL, Hostname/TLS-Prüfung, Local-Key, Gateway, Tool und Backend;
lediglich socket.getaddrinfo im isolierten Messprozess liefert für diesen Host
seine unmittelbar vorher live ermittelten Adressen. Keine IP festgeschrieben,
keine DNS-/Dienst-/Harness-Konfiguration geändert, keine Einkaufslistendaten
gecacht. Die einmalige Auflösung davor kostete 4.029 s und ist separat protokolliert.
Kein produktives Nachher: dies ist eine kontrollierte Diagnose des DNS-Anteils,
kein ausgerollter Fix. N=3 erlaubt keine belastbare p90-Aussage.

Direkte Todoist-GET-Proben auf dem n8n-Host, N=3: Tasks 0.201–0.317 s,
Sektionen 0.163–0.171 s, Summe 0.365–0.488 s; jeweils eine Seite.
Diese Stage-Proben liefen separat, nicht als Instrumentierung derselben
Gateway-Ausführung. n8n speichert erfolgreiche/fehlgeschlagene Ausführungsdaten
hier nicht; native Execution-Abfrage liefert keine erhaltene Einzel-Ausführung.
Deshalb keine erfundenen exakten Workflow-/Dispatch-Anteile. Bearer-/Todoist-
Credentials wurden nur auf ihrem bestehenden Host im Prozess verbraucht;
keine Werte oder privaten Listeninhalte ausgegeben/übertragen.

DNS direkt im Hermes-Container gemessen: remote-Gateway 4.077 s (AF_UNSPEC),
4.033 s (IPv4); n8n 4.052 bzw. 4.191 s. TCP danach 0.019–0.022 s,
TLS 0.029–0.037 s. Auch unauthentifizierte Health-GETs beider Dienste dauerten
jeweils etwa 4.1 s. Resolver: Docker 127.0.0.11, konfigurierte Weiterleiter
192.168.50.4, 100.100.100.100, 1.1.1.1. Welcher Weiterleiter/Timeout genau
ursächlich ist, wurde innerhalb dieser begrenzten Aufgabe nicht weiter auditiert.

Damit sind die historischen 15.5–16.4 s aggregierten Shopping-Spannen ausdrücklich
keine Todoist-Serverzeiten: mehrere Client-Aufrufe, Transport, DNS und interne
Readbacks stecken darin. Die heutigen Daten erklären den aktuellen Lesepfad;
sie beweisen die historische DNS-Situation nicht rückwirkend.

### Entscheidung, Tests und Grenzen

Kein gerechtfertigter Shopping-Code-Fix: Backend-Snapshot bereits unter einer
Sekunde im direkten öffentlichen Pfad; simple Parallelisierung könnte in diesen
Proben höchstens einen etwa 0.16-s-Leseschritt einsparen und beseitigte nicht den
nachgewiesenen 4-s-DNS-Anteil. Kein Check entfernt, keine Pagination verkürzt,
kein Listen-/Sektionen-Cache, keine Ersatzimplementierung. Routing über Tailnet
brachte in N=3 keinen belegten Gewinn und wurde nicht geändert.

Ein dauerhafter Fix betrifft den Resolver-/Container-Netzpfad von Hermes Local,
nicht nur das Shopping-Backend. Das liegt außerhalb der erlaubten isolierten
Shopping-Code-/Reload-Grenze. Deshalb keine n8n-Workflowwrites und keine
Shared-LiteLLM-/n8n-/Hermes-Restarts oder globalen Konfigurationsänderungen.
Maintenance HARD HOLD unverändert; keine Subagenten, Commits oder Pushes.

Vorhandene Tests erfolgreich, ohne reale Mutationen:
- node scripts/shopping/test_logic.js
- python3 scripts/shopping/benchmark.py --self-check

Die Live-Code-Knoten Plan, Verify first, Verify final beginnen exakt mit der
getesteten Repository-Datei scripts/shopping/logic.js. Tests prüfen u.a.
Stale-State, Duplikate/Varianten, Beschreibungserhalt, Merge-Readback vor Close,
Partial/Uncertain-Ergebnisse, idempotente Command-Erzeugung und Subtask-Abweisung.
Das ist kein realer Shopping-Schreibtest und kein vollständiger Workflow-Integrationstest.

Reproduzierbare, ausschließlich lesende Messung:
- python3 experiments/hyperqwen/shopping-latency-2026-11-12/backend_probe.py
- derselbe Aufruf mit --resolved-once: DNS-Diagnose im Probeprozess
- derselbe Aufruf mit --shopping-only: temporäre Discovery-Selektion im Probeprozess
- python3 experiments/hyperqwen/shopping-latency-2026-11-12/backend_direct_probe.py

Sanierte Evidenz: backend-evidence.json, backend-probe-repeat.jsonl,
backend-probe-resolved.jsonl. Letztere enthalten exakte n8n-Request-/Execution-IDs.
Keine Dateien im bestehenden Shopping-Implementierungspfad verändert.

## Follow-up: warum DNS vier Sekunden braucht (12.11., ca. 19:00–19:07 UTC)

**Bewiesen: Der Docker-DNS wartet vier Sekunden auf den nicht erreichbaren
Erstresolver 192.168.50.4, bevor er weiterfällt. Die öffentliche DNS-Antwort
benötigt danach nur einige Zehntelsekundenbruchteile.** Kein Fix angewandt.

### Tatsächlicher Resolverpfad

Hermes Local ist im eigenen Netzwerk hermes-agents_hermes-agents-local,
172.30.50.2/24, Gateway 172.30.50.1. Der Namespace wurde über den aktuellen
Container-PID 1270269 geprüft. hosts in nsswitch.conf: files dns;
resolv.conf: nameserver 127.0.0.11, search '.', ndots:0, edns0, trust-ad.
Keine expliziten glibc-timeout-/attempts-Overrides in dieser Datei.
HostConfig.Dns ist explizit [192.168.50.4, 100.100.100.100, 1.1.1.1].
Docker 29.8.1 nutzt diese Containerliste unabhängig vom Host-Resolver.

AI-Lab-Host dagegen: hosts files dns → systemd-resolved 127.0.0.53 →
aktuell 192.168.50.5 (NUC), 192.168.50.4 als Backup. Auf eth0 keine DNS-Suchsuffixe.
100.100.100.100 wird vom Host über 192.168.50.5 geroutet; die AI-Lab-Messung
ist kein direkter Zugriff auf einen lokalen Tailscale-DNS-Daemon. .4 liegt direkt
auf eth0, 1.1.1.1 geht über 192.168.50.1. Im Container laufen diese Verbindungen
über seine Bridge; Docker-Egress erlaubt DNS ausdrücklich zu den drei
konfigurierten Weiterleitern. Das Host-Resolver-Ergebnis wird nicht einfach an
Hermes durchgereicht.

### Einzelablauf: UDP A für n8n.kirelabs.org.

DNS-Metadatenaufnahme nur für die beiden angefragten Hostnamen und UDP-Port 53,
maximal 10 Sekunden, kein PCAP und keine anderen Nutzdaten. n8n-Aufruf mit
abschließendem Punkt schließt eine vorangehende Suchsuffix-Schleife aus.
Exakte Zeitstempel/Query-ID und Capture-Filter: dns-timeline.json.

| Ereignis | Abstand zum ersten Weiterleiten |
|---|---:|
| Docker fragt 192.168.50.4 | 0.000 s |
| Ohne Antwort: nächste Anfrage an 100.100.100.100 | 4.001278 s |
| Tailscale-Adresse antwortet SERVFAIL | 4.002059 s |
| Docker fragt 1.1.1.1 | 4.002461 s |
| 1.1.1.1 antwortet erfolgreich | 4.046898 s |

Der vollständige getaddrinfo-Aufruf dauerte 4.054869 s. Der zweite Weiterleiter
kostete selbst nur 0.781 ms, die letzte DNS-Anfrage 44.437 ms. Keine zweite
Vier-Sekunden-Wartezeit im erfolgreichen A-Aufruf, keine glibc-Wiederholung nötig.
Docker-Journal meldet für die exakt passende erste Anfrage/Quellport 54830
um 19:02:30.885305 UTC read UDP ... ->192.168.50.4:53: i/o timeout.
ARP-Nachbareintrag für .4: FAILED. Die .4-DNS-Egress-Allow-Regel existiert.
Damit ist Erreichbarkeit des Erstresolvers das Problem, nicht eine hier
nachgewiesene langsame Pi-hole-Verarbeitung. Ob der Pi ausgeschaltet ist oder
seine LAN-Anbindung ausfällt, wurde nicht geprüft; Maintenance bleibt unberührt.

### Vergleichsproben und Ausschlüsse

Identische Namen: litellm-remote.kirelabs.org und n8n.kirelabs.org.
Libc: je Name/Familie zwei Proben, also N=4 pro Tabellenzeile über beide Namen.

| Ort / getaddrinfo-Familie | Bereich s | Ergebnis |
|---|---:|---|
| Host / AF_UNSPEC | 0.00049–0.00236 | A erfolgreich |
| Host / AF_INET | 0.00025–0.00169 | A erfolgreich |
| Host / AF_INET6 | 0.00036–0.00067 | keine IPv6-Adresse |
| Hermes / AF_UNSPEC | 4.03960–4.06346 | A erfolgreich |
| Hermes / AF_INET | 4.03093–4.04380 | A erfolgreich |
| Hermes / AF_INET6 | 8.05352–8.08773 | keine IPv6-Adresse |

IPv4 allein ist also ebenfalls langsam. Reine AF_INET6-Aufrufe ohne finalen Punkt
laufen länger; mit explizitem finalen Punkt je Name eine Probe: 4.044/4.057 s,
weiterhin keine IPv6-Adresse. Zusätzlicher glibc-Such-/Retrydurchlauf bei negativem
AAAA-Ergebnis ist damit plausibel; dessen vollständiger Einzelpaketablauf wurde
nicht aufgezeichnet. Das ändert den bewiesenen viersekündigen Erstresolver-Timeout
nicht. IPv6 abzuschalten wäre kein Fix für die langsamen IPv4-Antworten.

Direkte DNS-Matrix: je Ort/Server/Transport ein A und ein AAAA für beide Namen,
insgesamt 80 kleine DNS-Abfragen. Container-Netznamespace mit Host-stdlib gesetzt,
DNS-Server explizit adressiert; keine libc-/Suchsuffix-Interpretation im Raw-Test.

- Host 127.0.0.53 und NUC .5: UDP etwa 0.3–1.3 ms. Host .5 TCP 8–23 ms.
- .4: Host und Container A/AAAA über UDP/TCP ohne Antwort innerhalb 1.2 s;
  einmal TCP bereits mit OSError. Das ist ein begrenzter Reachability-Test,
  kein vollständiger Langzeit-Nachweis. Docker wartet im belegten Normalpfad 4 s.
- 100.100.100.100: Host/Container SERVFAIL in ca. 0.3–12 ms, beide Recordtypen,
  UDP und TCP. Ursache dieses SERVFAIL nicht weiter untersucht; es erklärt nicht
  die erste Vier-Sekunden-Pause.
- 1.1.1.1: erfolgreiche UDP-Antworten 24–57 ms, TCP 44–70 ms;
  A und AAAA werden beantwortet, AAAA ohne nutzbare IPv6-Adresse.
- Docker 127.0.0.11: UDP A/AAAA jeweils 4.030–4.038 s. TCP dagegen variabel
  0.218–3.191 s: fehlgeschlagener TCP-Verbindungsaufbau zum Erstresolver kann
  früher abbrechen. Kein Beleg für eine allgemeine UDP-Störung.
- NUC .5 direkt aus dem Container ist derzeit nicht als DNS-Ziel freigegeben:
  UDP Timeout, TCP sofort abgewiesen. Live HERMES-EGRESS erlaubt .5 nur TCP 443,
  DNS 53 aber nur .4, 100.100.100.100 und 1.1.1.1; anschließendes REJECT für
  private Netze. Daher würde ein isolierter Resolvertausch ohne ACL-Anpassung
  nicht genügen. Keine Firewallregeln geändert.

Die Abfragen sind absichtlich begrenzt und nicht als Performance-Benchmark
belastbarer Perzentile gedacht. DNS-Matrix und libc-Ergebnisse liegen vollständig
saniert in dns-matrix.jsonl und dns-libc.jsonl; Nachrechnung braucht keine Secrets.

### Kleinste vorgeschlagene Korrektur – NICHT angewandt

Nur für AI-Lab/Hermes Local in group_vars/ailab_ubuntus.yml die Variable
hermes_docker_dns_servers auf den aktiven NUC-Resolver zuerst projizieren,
vorzugsweise aus internal_dns_resolvers (aktuell .5); bestehende benötigte
Tailnet-/Public-Fallbacks bewusst erhalten. Der aktuell nicht erreichbare Pi
gehört gemäß group_vars/all/internal_dns.yml nicht in die aktive Resolverliste.
Nicht das gemeinsame Rollen-Default für sämtliche anderen Hermes-Profile ändern.

Die Variable steuert bereits beide notwendigen Stellen:
roles/hermes_docker/templates/docker-compose.yml.j2 (dns) und
roles/hermes_docker/templates/hermes-docker-firewall.sh.j2 (UDP/TCP-53-Allowlist).
Beide müssten gezielt zusammen reconciled werden. Die derzeitige Rolle verwendet
für ihren normalen Compose-Up recreate: never; bloßes Rendern wäre daher kein
Nachweis, dass die neue Docker-DNS-Liste aktiv ist.

Aktivierung benötigte eine kontrollierte Neuerstellung nur des betroffenen
Hermes-Local-Containers mit derselben Image-/Datenkonfiguration (kurze Hermes-
Unterbrechung) und das gezielte Anwenden seiner DNS-Egress-Regeln. Kein Docker-
Daemon-, LiteLLM-, n8n-, Pi-hole- oder Host-Resolver-Neustart ist dafür grundsätzlich
nötig. Weitere Compose-Dienste mit dieser DNS-Liste müssten vor einer Umsetzung
als eigener Umfang geprüft werden, nicht ungefragt mitgestartet werden.
Für die jetzige READ-ONLY-Aufgabe wurden weder diese Dateien noch Laufzeitregeln
oder Container verändert. Maintenance/Modelle/Einkaufsliste unangetastet.

Runnable DNS-Proben, nur bestehende Python-stdlib plus SSH:
- python3 experiments/hyperqwen/shopping-latency-2026-11-12/dns_probe.py
- python3 experiments/hyperqwen/shopping-latency-2026-11-12/dns_libc_probe.py

Die Programme schreiben remote keine Dateien. Matrix verwendet Lesenzugriff auf
Docker-Metadaten und setns, keine Namespace-/Netzwerkkonfigurationsänderung.

Abschließende Scope-Prüfung: Der aktuelle Compose-Graph unter
/opt/hermes-agents/docker-compose.yml enthält genau einen Dienst mit eigener
DNS-Liste: hermes-local. Die minimale geplante Container-Neuerstellung betrifft
somit genau diesen Dienst; keine DNS-Sidecars im aktuellen Graphen. Sein PID war
nach der gesamten Untersuchung weiterhin 1270269.

## Produktionsfix freigegeben und ausgeführt: NUC primär, Pi sekundär

Daniel bestätigte, dass der Pi seit dem Umzug absichtlich offline ist und später
zurückkehrt. Daraufhin wurde ausschließlich Hermes Local auf AI Lab korrigiert.
Produktionscontainer neu gestartet am **12.11.2026 19:55:16.309 UTC**.

### Permanente Quelle und exakter Eingriff

- group_vars/ailab_ubuntus.yml: AI-Lab-spezifische hermes_docker_dns_servers-Liste
  aus bestehenden Adressvariablen: **192.168.50.5, 192.168.50.4,
  100.100.100.100, 1.1.1.1**. Pi ausdrücklich als zweiter Fallback erhalten;
  Fleet-Default und andere Profile nicht geändert.
- roles/hermes_docker/README.md: knapper Hinweis zur abweichenden AI-Lab-Reihenfolge
  und gemeinsamen DNS-/Firewall-Reconciliation.
- Fokus-Playbook deploy-dns.yml lädt Rollen-Defaults ohne Rollen-Ausführung,
  rendert das vorhandene Firewall-Template mit dem Inventory-Override und reicht
  dieselbe DNS-Liste an reconcile_dns.py. Kein breiter Role-Apply.
- Bestehendes /opt/hermes-agents/docker-compose.yml nur im DNS-Block von
  hermes-local verändert; semantischer YAML-Vergleich stellt sicher, dass alle
  übrigen Werte identisch bleiben. Keine Env-/native Hermes-Konfigurationsänderung.
- Persistentes /usr/local/sbin/hermes-docker-firewall stimmt mit dem Rollen-Template
  überein; einziger Diff: zwei zusätzliche ACCEPT-Regeln von 172.30.50.0/24 nach
  192.168.50.5:53 (UDP und TCP). Live nur diese beiden Regeln vor die bestehenden
  DNS-Regeln eingefügt; keine Kette geflusht oder Firewall-Service neu gestartet.
  Nach Entfernen dieser zwei Regeln entspricht die gesamte Live-Kette exakt
  dem Vorher-Snapshot; private Netzsperren unverändert.
- Einziger Compose-Aufruf zur Neuerstellung, auf AI Lab:
  docker compose -p hermes-agents -f /opt/hermes-agents/docker-compose.yml up -d
  --no-deps --no-build --pull never --force-recreate hermes-local
  Vorher config -q und sh -n für das gerenderte Firewall-Script erfolgreich.

Der benannte daniel-homelab-Skill war in lokalen Skill-Verzeichnissen und den
bekannten AI-Lab-Skill-Wurzeln nicht vorhanden. Der vorhandene eng begrenzte
Compose-Workflow wurde verwendet. Kein fehlender Skill wurde installiert.

### Schutz und Readback

Privates Backup auf AI Lab, nur root: /opt/hermes-agents/backups/local-dns-20261112.
Enthält vorherige Compose-/Firewall-Dateien, private vollständige Docker-Inspects,
config.yaml/.env, Memories, konsistente SQLite-Backupkopie mit Live-WAL und
vorherige Firewall-Regeln. Keine Secrets in Controller-Artefakten.

Docker inspect HostConfig.Dns und deployed Compose bestätigen exakt die vier
Resolver in der neuen Reihenfolge. Beide .5:53-Regeln existieren. Nur hermes-local
hat eine neue Container-ID; sämtliche Nachbar-IDs, Image-IDs, Startzeiten und
Restart-Zähler blieben identisch. Auch der HyperQwen-Container blieb unverändert.
Exakte sanierte Vorher-/Nachher-Metadaten: production-evidence.json.

Hermes Local: identisches Image, identische Mounts und Env-Namen/Werte;
config.yaml und .env bytegleich, bestehende Memories bytegleich, Session-DB
identischer persistenter Inode und alle bis zum Snapshot gespeicherten
Message-IDs weiterhin vorhanden. Native Konfiguration einschließlich home-hermes
und lokaler/Remote-LiteLLM-Routen unverändert. Die erste Vergleichsprüfung hatte
nur wegen anderer Reihenfolge der Docker-Env-Liste angeschlagen; semantischer
Vergleich der identischen Einträge besteht. Kein Wert wurde zur Diagnose ausgegeben.

Native Bereitschaft: API /health HTTP 200; authentifiziertes /v1/models HTTP 200;
Gateway-PID/Lock-PID lebend und native gateway.sock per Unix-Socket erreichbar.
Keine Modellanfrage als Bereitschaftstest.

### Tatsächlich produktive Vorher-/Nachher-Messung

Identisches backend_probe.py **ohne** --resolved-once oder --shopping-only:
Hermes-Local-Container, reales Local-Token, normale Remote-Gateway-Selektion,
shopping-shopping_snapshot, nur Lesen. Neue Serien unmittelbar vor/nach Fix.
Alle sechs Snapshots complete=true und richtiges Projekt.

| Zustand | N | Median s | Bereich s |
|---|---:|---:|---:|
| Produktion vorher | 3 | 6.671 | 5.139–6.952 |
| Produktion nach Fix | 3 | 0.919 | 0.897–0.968 |

Request-/Execution-IDs und Einzelwerte: production-before.jsonl,
production-after.jsonl; reproduzierbare Zusammenfassung production-summary.json.
Kleine Stichprobe: kein p90 oder allgemeiner Langzeit-SLO abgeleitet.

DNS nach Fix: gleiche externen Namen mit AF_UNSPEC/AF_INET/AF_INET6 je zweimal;
production-dns-after.jsonl. A/AF_UNSPEC ohne Vier-Sekunden-Pause; negative AAAA-
Ergebnisse ebenfalls sofort. Zusätzlich normale LAN-Auflösung homelab-nuc.lan
und ailab-ubuntu.lan erfolgreich; je drei A/AAAA-Proben für NUC-LAN und die beiden
externen Namen kosteten maximal 9.1 ms einschließlich erster LAN-Abfrage.

Begrenzte DNS-Metadatenspur nach Fix: beide externen A-Anfragen gehen unmittelbar
zu .5 und werden beantwortet; **keine Anfrage zu .4**, obwohl dessen Eintrag
in Compose und HostConfig.Dns erhalten ist. Spur in production-evidence.json,
privates Original dns-after-trace.txt im Backup. Kein Ausfall simuliert, Pi nicht
kontaktiert oder wiederhergestellt. Seine künftige erfolgreiche Übernahme bleibt
bis zur Rückkehr ungetestet.

### Befehle, Checks, Idempotenz und Rollback

Aus Repository-Wurzel:
- uv run ansible-playbook experiments/hyperqwen/shopping-latency-2026-11-12/deploy-dns.yml --syntax-check
- dasselbe Playbook mit -e dns_mode=check: vorab nur DNS-Block und zwei Regeln geplant
- dasselbe Playbook mit -e dns_mode=apply: changed=1, failed=0
- dasselbe Playbook mit -e dns_mode=verify: changed=0, failed=0, Schutzchecks bestanden
- wiederholtes -e dns_mode=apply: **changed=0, failed=0**, kein zweites Recreate
- abschließend --check -e dns_mode=check: would_change=false, changed=0
- node scripts/shopping/test_logic.js: bestanden
- python3 scripts/shopping/benchmark.py --self-check: bestanden
- git diff --check: bestanden

Logs: production-apply.log, production-verify.log, production-idempotence.log,
production-final-check.log. Der erste Render-Versuch materialisierte zu viele
unbenötigte Defaults und scheiterte vor jedem Remote-Eingriff; das Fokus-Playbook
übergibt seitdem nur die vom Firewall-Template benötigten Variablen.

Vorbereiteter Runtime-Rollback: dasselbe Fokus-Playbook mit -e dns_mode=rollback
stellt die beiden gesicherten Dateien wieder her, entfernt genau die zwei neuen
ACL-Regeln und erstellt ausschließlich hermes-local ohne Pull/Build/Dependencies
neu. Niemals dabei die alte Session-DB zurückkopieren. Alternativ root-lokal:
python3 /opt/hermes-agents/backups/local-dns-20261112/reconcile.py rollback
mit stdin aus derselben Backup-Directory-Datei input.json.
Für dauerhaften Source-Rollback nur den neu hinzugefügten AI-Lab-DNS-Override
entfernen, keine ganze concurrently bearbeitete Gruppendatei zurücksetzen.
Rollback würde die bekannte Pi-Timeout-Situation wiederherstellen und wurde
nicht probeweise aktiviert.

Keine Shopping-Schreibaktionen, Pi-Aktionen, LLM-Containerneustarts, Pulls,
Builds, Upgrades, anderen Hermes-Profiländerungen, Commits oder Pushes.
Maintenance HARD HOLD blieb unverändert.

## Autorisierter vollständiger Dialog nach DNS-Fix: ein Add + Cleanup

**Akzeptanz erfüllt: ein Testartikel durch den echten Local-Agenten angelegt,
exakt unabhängig gelesen, durch denselben Agenten erledigt und unabhängig als
nicht mehr aktiv bestätigt. Alle 22 vorherigen Nicht-Testeinträge unverändert.**

Zeitpunkt 12.11.2026, 21:35 UTC. Ein frischer isolierter Dialog über die native,
installierte und authentifizierte Hermes-Local-API auf Port 8642: POST /v1/runs,
GET /v1/runs/{id}/events, Status-Readback. Kein Hermes-CLI-Ersatzprozess und keine
AIAgent-Direktinstanz. Installierte Handler /opt/hermes/gateway/platforms/
api_server_runs.py wurden vorab für Schema, Session-Continuation, Idempotency-Key
und terminale Events geprüft. Der Request setzte nur input, session_id und den
öffentlichen API-Modellnamen hermes-local; keinerlei Systemprompt-, Tool-,
Thinking-, Sampling-, Tokenlimit- oder Provider-Overrides. Normaler Skill/Grant-
und Global-Modellpfad. Die Skills einkaufsliste und einkaufsliste-patches wurden
vom Agenten tatsächlich geladen; diese Auswahl wurde nicht vorgegeben.

### Identität und verifizierte Bereinigung

- Session: shopping-e2e-20261112-16e6ca313004
- Add-Run: run_314bcdf0e1524a22a9fe763b98e2b707
- Cleanup-Run: run_1430fe0c06f34538908c80051990fd11
- Testname: Hermes-Latenztest-16e6ca313004
- Beschreibung exakt: TEST, NICHT KAUFEN. Synthetischer Latenztest.
- Todoist-ID: **6j23hfgvVrHhj2j7**
- Projekt: 6Jhc7FCRmrMQPgW7; bestehender Abschnitt Woanders,
  ID 66q7gqf4JJQmRWvf. Kein Abschnitt angelegt.

Baseline und unabhängige Readbacks über die offiziellen Todoist-MCP-Tools am
bestehenden Remote-Gateway mit Local-Key, nicht allein aus der Agentenantwort:
find-tasks mit projectId, responsibleUserFiltering=all, vollständiger Pagination;
find-sections vor der Add-Anfrage. Vorher kein Nonce-Treffer. Nach Add genau ein
Treffer, exakter Name, Beschreibung, Projekt und Abschnitt, ID oben. Danach
Local explizit nur diesen Test erledigen lassen. Final keine aktive Nonce und
keine aktive Test-ID, wieder 22 Einträge. Kanonischer Vergleich aller gelieferten
Nicht-Test-Taskobjekte: keine hinzugefügten, entfernten oder veränderten IDs.
Es gab keine concurrent Familienänderung in diesen Readbacks; nichts wurde
zurückgesetzt. Keine direkte Fallback-Mutation nötig, keine permanente Löschung.

Der Trial-Code enthält eine finally-Bereinigung für exakt neue Nonce-IDs und
replayed keine Add-Anfrage. Der erste Scriptstart scheiterte vor Baseline/Run
an einem fehlenden stdlib-Import, ohne Shopping-Schreibaktion. Nach Korrektur
lief genau ein Add und ein Cleanup durch. Weitere mutierende Wiederholungen
sind nicht durchgeführt; das archivierte Script verlangt nun ein ausdrückliches
Ausführungsflag und erneute Autorisierung. Die Nachrechnung ist rein lokal.

### Gemessene servernahe E2E-Zerlegung

Beginn unmittelbar vor POST vom Client im Hermes-Container bis Empfang des
nativen run.completed mit finaler Assistant-Antwort. Keine künstliche DNS-
Auflösung, kein Tool-only-Benchmark. API-Annahme nach 0.061/0.032 s; dies ist
keine isolierte Queuezeit. Finalantworten 145 bzw. 114 Zeichen.

| Messung | Add, frischer Dialog | Cleanup, gleicher Dialog |
|---|---:|---:|
| Client POST → finale Antwort | **21.462 s** | **12.344 s** |
| Summierte Gateway-LLM-Zeit | **13.736 s (64.0%)** | **6.785 s (55.0%)** |
| LLM-Aufrufe | 5 | 3 |
| Tool-Runden | 4 | 2 |
| Einzelne Tool-Aufrufe | 5 | 2 |
| Vereinigte Tool-Spannen, parallel nur einmal | 6.307 s | 5.204 s |
| Davon Shopping Snapshot + Apply | 5.982 s | 5.204 s |
| Rest außerhalb dieser Spannen | 1.418 s | 0.354 s |

**Größter gemessener Anteil sind jetzt die aufeinanderfolgenden LLM-Runden.**
Add benötigt Skill-Laden, Discovery, Snapshot, Apply-Planung und Finalantwort;
Cleanup im bestehenden Kontext nur Snapshot, Apply und Finalantwort. Das ist
keine isolierte Aussage über Prefill/Decode oder über einen warmen Alltags-Add.
Der Add-Turn ist durch die frische Sitzung und expliziten Testauftrag geprägt.

Einzelne tatsächliche Tool-Spannen aus gepaarten nativen SSE-Zeitstempeln:
- Add: zwei parallele skill_view, gemeinsam 0.281 s; tool_search 0.044 s;
  mcp__litellm_remote__shopping_shopping_snapshot 3.165 s;
  mcp__litellm_remote__shopping_shopping_apply 2.817 s.
- Cleanup: derselbe Snapshot 0.913 s, Apply 4.291 s. Beim Cleanup ist Apply die
  längste einzelne Phase, auch wenn die Summe der drei LLM-Aufrufe größer ist.

Das native event.duration-Feld war hier immer 0; es wurde ausdrücklich NICHT
als Latenz verwendet. Start/Ende derselben tool_call_id liefern die Spannen.
Die beiden parallelen Skill-Aufrufe werden in der Gesamtzeit vereinigt,
nicht doppelt aufsummiert. Shopping-Spannen enthalten MCP/Dispatch sowie interne
Validierung/Schreiben/Readback, nicht nur Todoist-Serverlaufzeit. Die langsame
erste Snapshot-Spanne wurde nicht ohne weitere Evidenz einem Cache oder DNS
zugeschrieben. Keine Änderung an Skills, Prompts oder Runtime vorgenommen.

### LLM-Telemetrie, Cache und Messgrenzen

Alle acht Gateway-Requests exakt dem Local-Key hermes-ailab-local,
Modellgruppe home-hermes und den zwei Turnfenstern zugeordnet; alle teilen
Gateway-Session 01a1d1af8ede7d60b835beb7444b3e28. Anzahl und Prompt-/Output-
Summen stimmen mit nativer Usage und Hermes-SessionDB überein. Konkretes
Gateway-Modell openai/Qwen3.8-27B-Instruct-AutoRound-vLLM. Live-Backend weiterhin
kirelabs/hyperqwen:6ab9bd0, gestartet 08.11. 23:09:17.965 UTC, unveränderter
HyperQwen-Container. Hermes-Session speichert home-hermes. Native runtime-Felder
im Run-Status waren leer; deshalb keine Identitätsbehauptung allein daraus.
Kein Modellwechsel oder zusätzlicher Modelltest.

- Add: 10778–17700 Prompttokens je Call, Summe 72111 über 5 Calls,
  davon 53568 als cached_tokens gemeldet; Output 847, davon Reasoning 493.
- Cleanup: 17838–22174 Prompttokens je Call, Summe 61762 über 3 Calls,
  davon 53568 gecacht; Output 438, davon Reasoning 113.
- Über beide Turns: 26737 ungecachte + 107136 gecachte Prompttokens;
  Tokenzahlen sind wiederholt verarbeiteter Kontext, keine einmalige Textlänge.
  Schon der erste Call hatte 5184 gecachte Prompttokens: frische Session ist
  ausdrücklich kein kalter Backend-/Prefixcache.
- Alle Gateway-Requests success, attempted_retries=0, attempted_fallbacks=0.
  Native Tool-Events ohne Fehler. Keine belastbare separate Queue-, TTFT-,
  Prefill- oder Decode-Messung; completionStartTime nur als Rohzeit erhalten.
- Texttest. STT, TTS, Telefon/Telegram/HA-Zustellung und Clientnetz vor dem
  lokalen API-Aufruf nicht enthalten. Kein Voice-End-to-End-Versprechen.
- Je N=1 Add/Cleanup; keine Mediane/p90 oder kausaler Strata-Vergleich.

Add: 21:35:05.664–21:35:27.126 UTC; Cleanup:
21:35:31.366–21:35:43.710 UTC. Summe der Agenten-Turns 33.805 s.
Vom ersten Add-Request bis Cleanup-Finalantwort 38.046 s einschließlich 4.240 s
unabhängigem Zwischenreadback. Bis unabhängig verifizierter Bereinigung
44.740 s; diese zusätzlichen Kontrollaufrufe sind separat und keine Agenten-LLM-
Latenz. Keine realen Einkaufsartikel geändert.

### Artefakte und Wiederholbarkeit ohne neue Mutation

- e2e-trial.jsonl: sanierte native Events, Session/Run/Test-ID, Readback-Ergebnis;
  keine fremden Artikel, Prompts, Toolargumente oder Antwortinhalte gespeichert.
- e2e-telemetry.json: numerische Message-/Gateway-Einzelnachweise und Backend-ID.
  Message-IDs 46776–46793, acht Gateway-Request-IDs; persönliche Inhalte entfernt.
- e2e-summary.json und e2e-observations.csv: berechnete Zeit-/Tokenanteile.
- e2e_trial.py: archivierter autorisierter Mutationsablauf, NICHT unaufgefordert
  erneut starten. e2e_collect.py liest nur diese abgeschlossene Session.
- Rein lokale Nachrechnung:
  python3 experiments/hyperqwen/shopping-latency-2026-11-12/e2e_calculate.py
  Zweimal ausgeführt, identische Ergebnisse; Assertions zu Cleanup, unveränderten
  Nicht-Testeinträgen, Round-/Call-Anzahl, Tokenbilanz und Status bestanden.
- AST-/Syntaxprüfung der drei kleinen Scripts und git diff --check bestanden.

DNS-Reihenfolge bleibt .5, .4, 100.100.100.100, 1.1.1.1. Keine Deployments,
Neustarts, Core-/Config-/Skilländerungen, Commits/Pushes oder Maintenance-Aktionen
in diesem Versuch. Cleanup vollständig durch Local; direkte Notfallbereinigung
war nicht nötig.

## Optimierungsreview 13.11.2026: n8n, Modell und Skill – keine Aktivierung

**Priorität 1: Bootstrap-Metadaten/Skill so präzisieren, dass Skill-Laden und
Discovery in einer Runde stattfinden können. Ziel frisch 5 → 4 LLM-Aufrufe,
noch nicht am Modell nachgewiesen. Priorität 2: per-request Thinking nur als
isoliertes Qualitäts-/Parameterexperiment. n8n-Leseparallelität nachrangig;
kein Beleg, dass sie die 4.291 s Cleanup-Apply beseitigt.**

Keine neuen Shopping-Schreibaktionen, Modellaufrufe/Replays, Modelldownloads,
Loads, Restarts, Workflow-/Konfigurations-/Skill-/Memory-Edits, Commits oder Pushes.
Nur vorhandene SQLite-Evidenz, veröffentlichte Graphen, bestehende Modellmetriken
und Source gelesen. Dateien dieses Reviews ausschließlich im Experimentordner.
Der verifizierte Cleanup von gestern (Test-ID 6j23hfgvVrHhj2j7, 22 Nicht-Testitems
unverändert) wurde nicht durch neue Testmutationen ersetzt. Maintenance HARD HOLD.

### 1. Exakt was die fünf Modellrunden gemacht haben

Grundlage: Session shopping-e2e-20261112-16e6ca313004, Messages 46776–46793,
Gateway-Requests in e2e-telemetry.json. Zwecke aus den emittierten Toolcalls,
keine Veröffentlichung interner Reasoning-Texte. Detaillierte CSV:
optimization-rounds.csv. Zeiten sind Gateway-LLM-Wartezeiten, keine isolierte
Decodezeit. Cache-Spalte sind vom Backend gemeldete Prompt-Cachetokens.

| Add-Runde / Message danach | Emittierte Aktion | LLM s | Prompt | Cache | Output | davon Reasoning |
|---|---|---:|---:|---:|---:|---:|
| 1 / 46777 | skill_view(einkaufsliste) + skill_view(einkaufsliste-patches), parallel | 3.362 | 10778 | 5184 | 147 | 85 |
| 2 / 46780 | ein tool_search mit zwei Queries | 3.077 | 12887 | 9504 | 250 | 210 |
| 3 / 46782 | ein deferred tool_call: shopping_snapshot, args={} | 1.541 | 13487 | 11232 | 81 | 29 |
| 4 / 46784 | ein deferred tool_call: shopping_apply, eine Add-Operation | 4.071 | 17259 | 12096 | 302 | 159 |
| 5 / 46786 | finale Bestätigung, keine weiteren Tools | 1.685 | 17700 | 15552 | 67 | 10 |

Diese fünf LLM-Aufrufe zusammen 13.736 s. Das tatsächliche Laden der beiden
Skills dauerte gemeinsam 0.281 s, nicht 3.362 oder 6.439 s. Runde 1 entschied
über das Laden; Runde 2 plante die Discovery nach dem Lesen. Der zweite Skill
ist daher nicht selbst ein zusätzlicher Modell-Roundtrip: beide wurden schon
parallel geladen. Einfach den leeren Patches-Skill zu entfernen spart keine
beobachtete Runde, höchstens Kontext/etwas Toolarbeit.

Discovery-Argumente waren queries=["todoist shopping snapshot", "todoist shopping
apply"]. Resultat lieferte beide Shopping-Namen und zusätzlich einen irrelevanten
delegate_task-Treffer. Kein Delegate wurde aufgerufen. Genau EIN Search, kein
tool_describe. Die verkürzte Discovery liefert Required-Felder statt vollständiger
Schemas; der Hauptskill liefert die Array-/Expected-State-Form. Das war hier
hinreichend: Operations war ein Array, nicht stringifiziert.

Snapshot 46783: complete=true, 22 Tasks, 20 Sektionen,
request_id=shopping-47889-1794519318138. Apply 46784 kopierte genau diese ID,
operations=[{action:add, content:synthetischer Testname, description:Testmarker,
section:Woanders, expected_candidates:[]}]. Resultat 46785: verified=true,
Index 0, action=add, exakte neue Test-ID, status=verified.

Cleanup im bestehenden Kontext:

| Runde / Message danach | Aktion | LLM s | Prompt | Cache | Output / Reasoning |
|---|---|---:|---:|---:|---:|
| 1 / 46789 | Snapshot | 1.643 | 17838 | 16416 | 135 / 83 |
| 2 / 46791 | Apply mit genau einer complete-Operation und frischem Expected-Task | 3.985 | 21750 | 16416 | 250 / 24 |
| 3 / 46793 | finale Bestätigung | 1.157 | 22174 | 20736 | 53 / 6 |

Snapshot 46790: complete=true, 23 Tasks, 20 Sektionen,
request_id=shopping-47895-1794519333904. Apply kopierte diese ID und übergab die
exakte Test-ID samt aktuellem Expected-Task einschließlich Beschreibung/Abschnitt/
Komplexitätsflags. Resultat 46792: verified=true, action=complete, richtige ID,
status=verified. Kein generisches Todoist-Tool, kein zusätzlicher Fetch/Readback
vom Agenten nach verified. Die unabhängigen Vorher-/Nachher-Reads des Testleiters
gehören nicht zu diesen Agentenrunden und dürfen nicht als redundante Agenten-
Arbeit wegrationalisiert werden.

Unvermeidbar unter dem aktuellen Vertrag: frischen vollständigen Zustand lesen,
Plan darauf bilden, Apply mit interner Verifikation, finale wahrheitsgemäße
Antwort. Drei Modellaufrufe sind der beobachtete steady-state Ablauf. Eine
finale Bestätigung aus Toolresultaten hart zu templaten wäre eine Core-/UX-
Änderung und ist kein hier vorgeschlagener Skill-Fix. Der separate Bootstrap-
Discovery-Roundtrip ist der konkrete vermeidbare Kandidat; nicht die Prüfungen.

### 2. n8n: aktive Graphen, API-Aufwand und vorhandene Datenlücke

Native Read-Tools mit aktuellem Schema verwendet: n8n_get_workflow mode=active
für Snapshot DvIUXUvO0fGnXseG, Apply woGpVPKNAKntvUJY und Frontend iwne0jSsKHaOLMj0.
Aktive Versions-IDs unverändert seit 29.09.:
88fac9e1-dd9e-4aa9-8861-60fa96e5cd30,
570027cb-8967-4474-aa8b-c716163778df,
10d8dcb9-7138-4cd4-aee3-24f74d3a2501.
Sanierte Graph-/Parameter-Fakten: optimization-workflow-facts.json.
Die drei Live-Plan-/Verify-Codeknoten beginnen exakt mit scripts/shopping/logic.js.

Snapshot-Execution-IDs **47889** und **47895** stehen tatsächlich in den
aufgezeichneten Snapshot-IDs. Native execution get/preview liefert für beide
NOT_FOUND; Apply-Execution-Liste leer. Alle drei Graphen haben
saveDataSuccessExecution=none und saveDataErrorExecution=none. Deshalb fehlen
historische Knotenzeiten, konkrete Pagination-/Retryzähler und die eigenständigen
Apply-Execution-IDs. Apply gibt die kopierte SNAPSHOT-request_id zurück; das ist
nicht die ID seiner eigenen Ausführung. Keine IDs aus fortlaufenden Nummern geraten,
kein mutierender Workflow für Messdaten erneut ausgeführt.

Quellen und logischer Pfad:
- scripts/n8n_shopping_experiment.json:18–135: GET tasks und GET sections,
  unabhängig, aber hintereinander; projektgebunden, limit=100, Cursor bis Ende,
  höchstens 100 Seiten, complete bleibt bei Restcursor false. Kein Assignee-
  Filter: alle Zuständigen bleiben enthalten.
- scripts/shopping/deploy.py:24–44,58–64: Initial-Snapshot im Agenten; Apply
  Read current → Plan → Sync-Write first → Read after first → Verify first.
  Für diesen Add/Complete kein Merge-Zweig erforderlich. Jeder dieser Read-
  Knoten ruft denselben vollständigen Snapshot auf.
- Damit pro aufgezeichnetem Änderungs-Turn drei Snapshot-Ausführungen und ein
  Sync-Write: **mindestens sechs GET-Requests + ein POST**, bei je einer Seite
  und ohne Retry genau diese sieben. 22/23 Tasks und 20 Sektionen passen in je
  eine 100er-Seite, beweisen ohne Execution-Daten aber keine tatsächlich gezählten
  HTTP-Versuche. Merge hätte nach sicherem Survivor-Readback einen weiteren
  Write + vollständigen Readback. Es gibt keinen Sleep-/Wait-Knoten im Normalpfad.
- Beide GET-Knoten: retryOnFail=true, maxTries=2, waitBetweenTries=1000 ms;
  Wartezeit nur bei Fehlern. Sync-Schreiben wird nicht blind retryt. Lock ist
  fail-closed mit busy-Ergebnis, keine absichtliche Poll-/Sleep-Schleife.
  Nicht gespeicherte interne Read-Retries lassen sich im Einzelversuch weder
  beweisen noch ausschließen. Gateway attempted_retries=0 schließt sie nicht aus.
- scripts/shopping/logic.js:7–26,34–52,86–117: Vollständigkeit/Projekt, Expected-
  State und Varianten, UUIDs, Abschnittsauflösung, tatsächlicher Readback,
  Beschreibungserhalt vor Merge-Close. Command-Batching bis 25 bereits vorhanden.
  Der Test mit einem Artikel beweist keinen weiteren Batch-Gewinn.

Gemessen im echten Dialog: Snapshot/Add 3.165 s, Apply/Add 2.817 s;
Snapshot/Cleanup 0.913 s, Apply/Cleanup 4.291 s. Das sind Agenten-Toolspannen
inklusive Dispatch/Verbindung/Gateway/n8n/Todoist und interner Readbacks. Ohne
historische n8n-Knotenzeiten kann der Unterschied 4.291 vs. 2.817 s keinem
konkreten Knoten, Retry oder Todoist-Server zugerechnet werden. Insbesondere ist
nicht belegt, dass der erste Snapshot DNS, ein Cold-MCP-Handshake oder ein Retry war.

Vorhandene separate Read-only-API-Proben von gestern: GET tasks 0.201–0.317 s,
GET sections 0.163–0.171 s, je eine Seite. Ideales Parallelisieren ersparte in
jenen Proben einen etwa 0.16-s-Leseschritt pro Snapshot, grob 0.49–0.51 s über
drei Snapshots. **Nur eine aus separaten Proben abgeleitete Schätzung**, kein
Apply-A/B und kein Abzug von 4.291 s. Einfach zwei Branches in einem v1-
Ausführungsgraphen anzulegen garantiert keine gleichzeitigen HTTP-Requests.
Eine echte Parallelisierung müsste beide authentifizierten Leseoperationen
sicher unterstützen, ohne Tokens in Code/Prompts/Logs zu duplizieren; das ist
hier nicht als kleine sichere Workflowänderung nachgewiesen.

Readbacks/Read current entfernen, alten Snapshot blind wiederverwenden oder
Sektionen/Listendaten cachen wird nicht empfohlen. Das würde Konflikt-/Mengen- und
Variantenprüfungen schwächen. Complete-Verifikation prüft aktuell Abwesenheit der
exakten ID im vollständigen Projekt-Snapshot (logic.js:93), nicht ein globales
completed-Flag: bei gleichzeitiger menschlicher Verschiebung in ein anderes
Projekt kann das Ergebnis missverständlich sein. Diese bestehende Grenze ist
ein Grund gegen noch schwächeren Readback, kein hier vorgenommener Fix.

Payload/Serialisierung: Snapshot-Tooltexte 10469/10848 Zeichen für 22/23 Tasks
plus 20 Sektionen; kompakte innere JSON-Objekte 5933/6182 Zeichen. Applytexte
865/622 Zeichen, innere Objekte 313/149. Differenz umfasst auch Hüllen, nicht
nur Leerraum. Nach Snapshot wächst der Modellprompt um 3772/3912 Tokens,
einschließlich voriger Toolcall-/Historydaten. Eine proportionale Zeichen-zu-
Token- oder Zeitersparnis ist daraus nicht ableitbar. Prettifying erfolgt u.a.
im installierten n8n ToolWorkflow v1, ToolWorkflowV1.node.js:143:
JSON.stringify(response,null,2). Snapshot nutzt v2.2, Apply absichtlich v1.3
wegen des Array-Schemas (scripts/shopping/deploy.py:76ff). Ein shared Node-Patch,
blindes Versionsupgrade oder JSON-in-String mit geändertem Top-Level-Vertrag ist
kein kleiner freigegebener Shopping-Fix. Keine Daten-/Komplexitätsflags wegkürzen.

### 3. Modell: tatsächlich aktiv, Cache, Thinking und Grenzen

Live Image kirelabs/hyperqwen:6ab9bd0,
sha256:e0062715fd48ecee73c9155d9e9c0c5eabce0e257d4dce287b0f22de6023b76d,
Container seit 08.11.23:09:17.965 UTC unverändert. Long + DFlash2, TP2 GPUs0/1,
7 Drafttokens, drei Slots, Prefixcache an, INT8-Aktivierungen, qualifizierter
INT8-KV-Pfad mit 5905580032 Bytes KV/GPU, Max-Len 262136, BF16-Rechen-Dtype.
Owning source group_vars/all/llms.yml:462–515 und
roles/llm_inference/defaults/main.yml:15–18; Runtime-Whitelist und Image-ID
in optimization-evidence.json. Kein GPU2-Einsatz und kein alternativer Backendstart.

LiteLLM-live: konkretes 27B-Modell an ailab-ubuntu.lan:9292/v1,
use_chat_completions_api=true (Responses→Chat-Bridge), temperature=1.0,
top_p=.95, enable_thinking=true, reasoning_effort=low.
Hermes selbst home-hermes/custom:kirelabs-litellm, context_length=131072;
seine aktuelle Source-Kommentarzeile nennt noch Strata, was keine Backendidentität
belegt. Die Messprompts von 10778–22174 Tokens sind weit unter beiden Grenzen.
Deklarierter Output-Cap 32768 in llms.yml:29; das konkrete ursprüngliche Max-
Tokens-Feld der Backendrequests ist nicht gespeichert (keine erfolgreichen
request_dump-Dateien für diese Session). Aus 53–302 Outputtokens je Call folgt
kein Bedarf, allein für diese Messung Context/KV/Outputcap zu verändern.
Ein niedrigerer Cap macht bereits kurze Ausgaben nicht automatisch schneller;
zu kleine Caps könnten Tool-JSON/Reasoning abschneiden.

Schon Runde 1 hatte 5184 gecachte von 10778 Prompttokens. Insgesamt 107136
Cachetokens über acht Calls; Add 493/847 Outputtokens Reasoning, Cleanup
113/438. Fünf LLM-Runden und deren Kontext-/Outputaufwand sind deshalb ein
stärker belegter Hebel als das erneute Tuning eines vermeintlichen Kaltstarts.
Keine Tokens/s als Decodegeschwindigkeit aus LLM-Gesamtzeit berechnet.
completionStartTime im alten Telemetriefile ist mangels abgesicherter Bridge-
Semantik weiterhin keine belastbare TTFT; Queue, Prefill und Decode nicht getrennt.

Vorhandene periodische DFlash-Logs im tatsächlichen Zeitfenster:
21:35:18 Mean acceptance length 4.92 / 57.9%,
21:35:28 4.61 / 56.6%, 21:35:38 4.63 / 55.8%.
Das sind periodische Aggregatfenster, keine per-Request-/per-Round-Werte und
kein gemessener Vergleich gegen SPEC=off oder andere Draftlängen. Aktuelle
Prometheus-Counter und heute running=0/waiting=0 sind ebenfalls nur Live-
Aggregate; sie beweisen keine historische Queuefreiheit. Kein hinreichender
Grund, DFlash-Tokens, Quantisierung, Parallelisierung oder KV-Tuning umzubauen.

Per-Request Thinking: die installierte native API liest
model_options.reasoning.enabled=false bzw. reasoning_effort=none zu
reasoning_config.enabled=false (api_server_request_options.py:13–30;
api_server.py:269–292,2207). Ein numerisches thinking_budget/max_tokens wird
von diesem Decoder nicht durchgereicht. Ob der Off-Intent die konkrete
home-hermes-Alias-/Responses→Chat-Konfiguration samt gatewayseitigem
chat_template_kwargs.enable_thinking=true zuverlässig übersteuert, wurde
nicht durch einen zusätzlichen Modellrequest qualifiziert. Nicht als bereits
funktionierenden Shopping-Schalter ausgeben.

Der vorhandene -nothink-Gatewayeintrag schaltet außerdem temperature .7,
top_p .8 und presence_penalty 1.5 um. Ein bloßer Variantenvergleich wäre daher
kein isolierter Thinking-Test. Falls später getestet: gleicher geladener Backend,
identische Fixtures/Toolschemas, konstante Samplingwerte, nur Thinking ändern;
Toggling und Reasoningtokens tatsächlich readbacken. Keine globale Abschaltung.
493 weniger Reasoningtokens sind ein theoretischer Ausgabe-Spielraum beim Add,
keine nachgewiesenen eingesparten Sekunden. Falsches Dedup/Mengen/Section-Planning,
übergangene ASR-Unklarheit oder verfrühte Erfolgsbestätigung wären relevante Risiken.

In diesem Review bewusst kein neuer Modell-Replay. Die exakte serialisierte
Originalanfrage fehlt; rekonstruierte/parierte Fixtures wären kein vollständiger
Dialog-A/B. Die vorliegenden Messwerte und die nachfolgende Offline-Vertrags-
prüfung reichen für einen priorisierten Vorschlag, nicht für eine neue
Geschwindigkeitsbehauptung oder Produktionsfreigabe.

### 4. Skill/Bootstrap: exakte Quelle und minimaler Kandidat

Geladen wurden Message 46778 aus /skills/family/einkaufsliste/SKILL.md (4.0.2)
und 46779 aus /opt/data/skills/einkaufsliste-patches/SKILL.md (0.7.0).
Aktuelle Inhalte bytegleich zu den aufgezeichneten Inhalten, sanierte Kopien
loaded-einkaufsliste.md und loaded-einkaufsliste-patches.md.
Canonical owning working tree auf AI Lab:
/home/daniel/projects/agent-skills/skills/family/einkaufsliste/SKILL.md,
Repo-HEAD 1e4c25c13272eea745445ee40d4c79353aba352c; Hauptskill und References
haben dort bereits fremde uncommittete Änderungen. Kein Reset/Write dort.
Bind-Mount/Ownership in group_vars/ailab_ubuntus.yml:132ff.

Der aufbewahrte Systemprompt hat 10579 Zeichen, indexiert beide Skills und
enthält die lokale USER.md:9-Regel, vor Todoist-Aktionen beide Skills zu laden.
Der Hauptskill sagt dagegen am Ende, den Patches-Skill normal nicht zu laden.
Das sind kollidierende Anweisungen; der Agent folgte hier der persönlichen
Regel. Der Overlay ist leer, aber nicht ohne neue Freigabe zu löschen oder durch
Memory-Edit zu deaktivieren. Beide bereits parallel geladen: erwarteter Gewinn
seines Weglassens klein, keine Runde.

Kein tatsächlich ausgeführter alter Generic-Todoist-Pfad und kein doppeltes
Verifizieren entdeckt. Official fallback ist separat dokumentiert und war nicht
geladen. Hauptskill loaded-einkaufsliste.md:34–64 fordert bereits optimierte
Tools, ein Search für beide, ein Snapshot, ein gebatchtes Apply und keinen Fetch
nach verified. Produkt-/ASR-, Mengen-, Varianten-, alle Zuständigen-, vollständige
Pagination-, Section- und Unknown-Outcome-Verträge bleiben erhalten.

candidate-einkaufsliste.diff ist gegen exakt den geladenen/current Inhalt,
NICHT gegen den älteren Git-HEAD erstellt. Nur im Experimentordner, nicht aktiviert:
1. Kurze Description stellt schon im Skill-Index den Bootstrap voran:
   load skill + discover snapshot/apply together.
2. Discovery darf mit den vorgeschriebenen skill_view-Aufrufen in derselben
   Modellrunde stattfinden; keine Todoist-Aktion, Snapshot erst nach Skill-Read.
3. Profilpflichtige Overlays bleiben erlaubt; pauschalen Widerspruch am Ende
   durch Verweis auf diese Profilpflicht ersetzen. USER.md unverändert.
4. verified/already_present nur mit passender request_id, vollständiger
   Resultatanzahl/Indices, richtigen IDs und angefordertem Zustand bestätigen;
   kein redundanter Fetch nach intern exakt verifiziertem Ergebnis.

Erwartung: frischer Bootstrap möglicherweise eine Modellrunde weniger, Add
5→4, bei erfolgreichem Coalescing. Die bisherige Discovery-Runde kostete
3.077 s, aber dieser Wert kann NICHT direkt vom E2E abgezogen werden: erste
Antwort wird größer, Prompt-/Prefixcache und Planung ändern sich. Cleanup im
bestehenden Dialog bleibt voraussichtlich bei 3 Calls. Kein gemessener Kandidaten-
Speedup; Instruktionsbefolgung muss erst im Fixture-/Agententest gezeigt werden.

### 5. Priorisierte nächste Schritte und explizite Freigabegrenzen

1. **Skill/Index-Bootstrap zuerst, geringster Eingriff:** zunächst Read-only-
   Fixture-Replay muss zeigen, dass beide vorgeschriebenen Skills und Discovery
   in Runde 1 liegen, danach nur Snapshot/gebatchtes Apply/korrekte Bestätigung.
   Freigabe zur späteren Aktivierung beträfe nur den canonical Hauptskill-Diff,
   gezielte Aktualisierung der AI-Lab-Mountquelle und neue Test-Sitzungen;
   keine Workflow-/Modelldefault-/Memory-Änderung oder Container-Neuerstellung.
   Da die Quelle geteilt ist, ist der genaue Shared-Skill-Diff separat zu billigen;
   andere Profile nicht ungefragt ausrollen. Schutzfälle: unsicheres ASR fragt
   nach, Varianten/Mengen bleiben getrennt, assigned Tasks/pagination vollständig,
   partial/conflict/uncertain niemals Erfolg, kein Fetch nach verifiziertem Resultat.
2. **Modell/Thinking kontrolliert qualifizieren, potentiell größer aber riskanter:**
   nur den per-request Intent im isolierten Fixture-Harness durch den tatsächlichen
   Bridge-Pfad testen und dessen Wirkung prüfen. Keine neue Serving-Instanz,
   kein Aliaswechsel mit zusätzlichen Samplingänderungen, kein globaler Schalter.
   Erst bei gleicher Plan-/Validierungsqualität und nachvollziehbaren Tokens/
   Latenzen einen ausschließlich shopping-spezifischen Request-Mechanismus
   erwägen. Ein Skill allein setzt keinen echten Backend-Reasoningbudget-Parameter.
3. **n8n erst nach Stagetiming, kleinerer erwarteter Hebel:** nur die unabhängigen
   GETs innerhalb Snapshot untersuchen, ohne komplette Readbacks/Lock/UUIDs/
   Constraints zu entfernen. Vor Umsetzung müsste sichere authentifizierte echte
   Parallelität belegt sein. Approval-Scope dann nur Snapshot-Workflow
   DvIUXUvO0fGnXseG plus dessen vorhandene Source-Definitionen und Fixtures;
   wegen Aufruf durch Apply vorher alle Readbacks/Merge-Pfade prüfen. Kein
   n8n-/LiteLLM-/Hermes-Restart erforderlich, aber eine Workflow-Publikation wäre
   ein separater genehmigungspflichtiger Write. Aktuell keine solche Publikation.

Nicht addieren: möglicher Roundtripgewinn, Reasoning-Reduktion, kleinere Payloads
und Backend-Parallelität überlappen und verändern Cache/Sequenz. Die echte
Referenz bleibt 21.462 s Add und 12.344 s Cleanup, jeweils N=1. Kein neuer
Gesamt-Speedup wird behauptet.

### Offline-Prüfungen und Evidenz

- optimization-evidence.json: exakte synthetische Callargumente, nur strukturierte
  Resultatmetadaten, Skill-/Indexdaten, Live-Modellparameter und vorhandene Metriken;
  keine Familienartikel, Tokenkeys oder Reasoning-Texte.
- optimization-workflow-facts.json: aktive Graphen/Retryparameter, Versions-IDs,
  dokumentierte NOT_FOUND-Execution-Lücke.
- optimization-rounds.csv: alle acht gemessenen LLM-Runden/Tokenzahlen.
- candidate-einkaufsliste.md/.diff: vollständiger vorgeschlagener Hauptskill und Diff.
- node experiments/hyperqwen/shopping-latency-2026-11-12/proposal-check.js:
  bestanden. Immutable synthetische Offline-Verträge: Varianten/Mengen unverändert,
  vollständige Kandidatenmenge, Batch, incomplete-Fail-Closed, exakter Readback,
  Produktentscheidungsregeln und Profilpflichten erhalten. Beweist keine spätere
  Modell-Instruktionsbefolgung und keinen Speedup.
- node scripts/shopping/test_logic.js und
  python3 scripts/shopping/benchmark.py --self-check: bestanden; keine HTTP-Writes.
- git diff --check für die Review-Artefakte bestanden.

## Ordinal 7 — offizielle Qwen-Werte, echter HA-Prompt, natives Skill-Preload (13.11.2026)

Read-only-Followup, Erhebung 08:45 UTC. Keine Inferenz-/Shopping-Aufrufe,
Konfigurationsänderungen, Neustarts, Deployments oder Maintenance. Neue Dateien
nur hier: ordinal7-probe.py, ordinal7-evidence.json, ordinal7-check.py und
ordinal7-ha-skill-copy.diff. Bestehende fremde Änderungen bleiben unangetastet.

### 7.1 Qwen: NoThink entspricht der offiziellen Empfehlung

Am 13.11.2026 direkt abgerufen: [offizielle Qwen3.8-27B Model Card](https://huggingface.co/Qwen/Qwen3.8-27B),
Abschnitte API Usage/Best Practices. Keine Unsloth-/Drittanbieterempfehlung als
Ersatz. Die unterschiedlichen Moduswerte sind beabsichtigt und richtig:

| Parameter | offiziell Think / hier effektiv* | offiziell NoThink / hier effektiv* |
|---|---|---|
| temperature | 1.0 / 1.0 | 0.7 / 0.7 |
| top_p | 0.95 / 0.95 | 0.8 / 0.8 |
| top_k | 20 / 20 | 20 / 20 |
| min_p | 0 / 0 | 0 / 0 |
| presence_penalty | 0 / 0 | 1.5 / 1.5 |
| repetition_penalty | 1 / 1 | 1 / 1 |

*Effektiv aus live gerenderten Gatewayparametern, Prozessargumenten,
generation_config.json und installiertem vLLM-Fallbackcode hergeleitet;
kein neuer Inferenzrequest/Wire-Sampling-Mitschnitt. frequency_penalty=0 ist
hier neutraler vLLM-Default (in dieser Qwen-Empfehlung nicht separat genannt).
Kein expliziter seed. Der deklarierte Output-Cap bleibt 32768; das genaue
Outputlimit der ursprünglichen einzelnen Requests ist nicht gespeichert.
Locals Kontextlimit bleibt 131072, Backendlimit 262136. Think nutzt enable_thinking=true und reasoning_effort=low;
NoThink enable_thinking=false. Qwen erlaubt low ausdrücklich; Herstellerdefault
ist xhigh. preserve_thinking ist hier nicht überschrieben und im tatsächlich
installierten chat_template.jinja standardmäßig true. Kein Fehler daraus ableiten.

Live-Checkpoint: dense Qwen3.8-27B als HyperQwen-Transformation, nicht Flash-Next
MoE/Strata. Source pins roles/llm_inference/defaults/main.yml:15 ff.:
- target dbirks/Qwen3.8-27B-W4A16-AutoRound@1f05c441c4e64ae0549de44fa9ea5a6d43610314;
- Long/Fast head syvai/qwen3.8-27b-3090-fast-variant@124c14e7e8c7d2f5402933b9af368e772a9fcf0c;
- DFlash2 syvai/Qwen3.8-27B-DFlash2-W4A16@4d30ec736ffc6b8688dc2ae2b502d9b48bdec279.
Live /model/config.json nennt Qwen3_5ForConditionalGeneration/qwen3_5:
das ist die Architekturbezeichnung, kein Gegenbeweis zur 3.8-Checkpointidentität.
Kein neuer Hash aller Gewichte; die Identität beruht auf vorhandener Migration,
Pins, Mount und laufendem Prozess. Live Prozess ohne --generation-config override;
/model/generation_config.json enthält temperature=1, top_p=.95, top_k=20.

Präzise Parameterkette:
- group_vars/all/llms.yml:490–515 und Live /home/daniel/config/litellm/config.yaml:
  Think/NoThink-Overrides, in ordinal7-evidence.json whitelisted gespeichert.
- Backend /usr/local/lib/python3.12/dist-packages/vllm/config/model.py:354,1812–1890:
  generation_config=auto lädt model defaults.
- .../entrypoints/openai/chat_completion/serving.py:176 und protocol.py:684–692,721–734:
  Request > model generation defaults > neutrale API-defaults.
- /model/chat_template.jinja:46–58,119,175: Modus, effort, preserve_thinking.

Zwei legitime Fragestellungen getrennt halten: Ein Vergleich der beiden
herstellerempfohlenen Betriebsmodi darf deren jeweilige Samplingwerte verwenden.
Für die isolierte Wirkung allein des Thinking-Schalters müssten alle übrigen
Parameter gleich bleiben. Mehrere geänderte Parameter machen den empfohlenen
Modusvergleich nicht falsch; sie verhindern nur die Zuschreibung an einen
Einzelfaktor. Keine neue Messung oder Änderung dieser Defaults.

### 7.2 Tatsächlich aktiver Home-Assistant-Pfad und Prompt-Ursprung

Native, authentifizierte WS-Reads über bestehenden ha-mcp-Zugang:
assist_pipeline/pipeline/list und config/entity_registry/get. Kein Config Flow.
Bevorzugte Pipeline 01kvrqersdf1m8pen8635te58q (Local Hermes),
conversation.local_hermes_hermes_local_ai_agent → Integration local_openai,
Entry 01KVRPTJ1FPEA837PXKHHD5251, Conversation-Subentry
01KVRPW602YV1WE2J7WSFJYNP5, Integration-Version 1.15.1.
STT stt.openai / TTS tts.openai_streaming; prefer_local_intents=true.
Dies ist die bevorzugte Pipeline, kein Nachweis, dass jedes Satellitengerät
sie ausgewählt hat oder jede lokal erkannte HA-Intention Hermes durchläuft.

Endpoint http://ailab-ubuntu.lan:8642/v1, bestehender API-Key, Wert ausgelassen;
Modell hermes-local, server_options.pass_session_id=false. OpenAI-Client sendet
POST /v1/chat/completions, danach Local → home-hermes → bestehende
LiteLLM-/HyperQwen-Route. Auth bleibt unverändert. Kein externer Modellrequest
wurde zur Prüfung erzeugt.

config_entries/get_single liefert nur Entry-Metadaten, keine data/options.
Daher erlaubter enger Read-Fallback der bekannten Entry/Subentry aus
/home/nuc/config/home-assistant/.storage/core.config_entries. Dort liegt der
aktive Prompt in subentries[ID].data.prompt, NICHT Locals config.yaml oder im
HA-Skill. Entry modified_at=2026-11-11T11:46:09.321279+00:00.
Prompt 11,372 Zeichen, SHA256
2b135ddd7ad552cf753357384207801382c6c04710496f239a1093c500af3b10.
Keine Jinja-Marker/Templatevariablen im gespeicherten Benutzerprompt.
Keine privaten Personen-/Gerätedetails aus dem Gesamtprompt exportiert.

Exakte Assemblierung im installierten Code:
- HA custom_components/local_openai/conversation.py:105–131 nimmt den Prompt
  aus subentry.data und ruft chat_log.async_provide_llm_data auf.
- HA core components/conversation/chat_log.py:720–735 rendert mit ha_name,
  user_name, llm_context. Der konkrete Benutzerprompt verwendet diese Variablen
  nicht. :850–888 ergänzt gegebenenfalls API-Prompt, Datum/Uhrzeit und
  extra_system_prompt. Hier kein llm_hass_api, always_continue_conversation=false:
  daher kein HA-Toolprovider/API-Prompt. Datum/Uhrzeit wird ohne GetDateTime-Tool
  ergänzt: helpers/llm.py:48–51:
  `Current time is {{ now().strftime("%H:%M:%S") }}. Today's date is {{ now().strftime("%Y-%m-%d") }}.\n`
  Historischer exakter Renderzeitpunkt/extra_system_prompt nicht gespeichert.
- local_openai/entity.py:331–356 serialisiert role=system; :780–800 setzt Modell,
  temperature=.6 und Header; :813–836 übernimmt Messages; :884 sendet Chat API.
  chat_template_kwargs und request_body_parameters sind hier leere Listen.
- Hermes /opt/hermes/gateway/platforms/api_server_openai_routes.py:712–733
  extrahiert system-Messages als ephemeral_system_prompt, :936 fingerprinted
  ohne expliziten Session-ID-Header Prompt+erste Nutzerfrage, :948–950 übergibt.
- /opt/hermes/agent/turn_context.py:1424–1431 hängt HA-Text an den vollständigen
  gecachten Local-Systemprompt an. USER.md, MEMORY.md, Skill-Index und native
  Preloads werden dadurch NICHT ersetzt. Gleiche Systemrolle; kein technisch
  implementierter Konfliktlöser garantiert Vorrang des einen Texts.

Zusatzbefund Sampling: HA speichert/sendet temperature=.6. Der installierte
Hermes _request_agent_overrides (api_server.py:269–291) übernimmt nur
Modell/Provider/model_options, keine rohe temperature/top_p. Diese HA-Einstellung
wird somit nicht an die Modellrunde weitergereicht. Offline mit genau dieser
installierten Funktion und HA-ähnlicher Fixture geprüft. Kein Beleg für einen
abweichenden effektiven .6-Samplingpfad. Die API ist ein Agent-Endpunkt und kein
transparenter Inferenzproxy.

Konkrete widersprüchliche/duplizierte Instruktionen:

| Ursprung | Zeile / Befund |
|---|---|
| HA subentry prompt | 42: vollständiger Einkaufsskill unten bereits geladen, nicht erneut skill_view |
| derselbe HA-Prompt | 55–146: eingebettete Skill-Kopie, darunter 83–85 Discovery/Describe-Regeln; 146 kein patches-Skill im Normalpfad |
| Local /opt/data/memories/USER.md | 9: vor jeder Einkaufsaktion beide Skills einkaufsliste UND einkaufsliste-patches per skill_view |
| Local nativer Skill-Index | gecachter synthetischer Prompt Zeilen 40–41 bietet beide Beschreibungen an; generische Ladeanweisung ergänzt dies, lädt selbst keinen Volltext |
| kanonischer Hauptskill | /skills/family/einkaufsliste/SKILL.md:34 ff. optimierter Pfad; :106 nicht Referenz/patches im Normalpfad laden |
| lokale Overlaydatei | /opt/data/skills/einkaufsliste-patches/SKILL.md:2–16 beschreibt den Ergänzungsplatz; kein eigener Todoist-Backendpfad |
| Local MEMORY.md heute | keine Einkaufs-/skill_view-Pflicht gefunden. Historischer Prompt api-839494757132f81d enthielt zusätzlich alte MCP-Recovery-/Overlayverweise, heute kein Ursprung einer aktuellen Pflicht. |

Die HA-Kopie ist trotz gleicher Versionsaufschrift 4.0.2 bereits gedriftet:
5,496 Zeichen gegenüber 5,735 im aktuellen kanonischen Body. Es fehlen die
aktuellen litellm_remote-Namen; Referenzpfad ist noch absolut. Der vollständige
kleine Inhaltsdiff liegt in ordinal7-ha-skill-copy.diff. Keine davon ausgehende
Toolfehlbenennung im jetzigen HA-Dialog neu getestet. Präfixe werden im übrigen
HA-Prompt ausdrücklich nicht als geratene Toolnamen erlaubt.

Haushalts-Geräte-/Capability-Regeln bleiben persistent im echten vorhandenen
/opt/data/skills/home-assistant/home-assistant-mcp-toolset/SKILL.md: Einstieg
:11–14 sowie Voice-/Zugriffsabschnitte. Dieser Skill wurde vollständig gelesen;
er ist nicht der Ursprung der shopping-spezifischen Doppel-Ladepflicht.
Der ausdrücklich genannte Skill home-assistant-control-runtime wurde in den
verfügbaren Codex-Skillroots, Local-/externen Skillroots und ha-mcp-Ressourcen
nicht gefunden und konnte daher nicht geladen werden. Keine Ersatzinstruktionen
erfunden; die Prompt- und API-Aussagen oben beruhen auf echten Runtime-Reads.

Vergleich mit bisheriger Messung: shopping-e2e-20261112-16e6ca313004 war native
/v1/runs mit Nutzertext, ohne instructions/system_message/HA-Frontend. Sein
gecachter Systemprompt hat 10,579 Zeichen und die USER.md-Pflicht, keine HA-Kopie.
Deshalb sind seine 5 Runden KEIN Nachweis für 5 Runden über den heutigen HA-Prompt.
Historische HA-nahe Sessions api-839494757132f81d und api-2aa9041d2ee50326
speichern den Basis-Systemprompt, nicht den ephemeral HA-Text. Gateway-Spendlog
im bekannten Testzeitfenster hat messages={} und proxy_server_request=null.
Die exakten damaligen HA-Renderbytes sind damit nicht nachträglich bewiesen.
Der aktuelle HA-Konfigurations-/Quellpfad belegt das heutige Mitsenden, nicht
historische Promptgleichheit oder einen gemessenen HA-Preload-Speedup.

### 7.3 Ja: Shopping lässt sich nativ immer vorladen

Zuerst offizielle [llms.txt](https://hermes-agent.nousresearch.com/docs/llms.txt),
danach [Konfiguration](https://hermes-agent.nousresearch.com/docs/user-guide/configuration#auto-loading-skills-every-session),
[Skills](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills),
[API/Runs](https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server),
[Prompt-Assembly](https://hermes-agent.nousresearch.com/docs/developer-guide/prompt-assembly)
und [Context files](https://hermes-agent.nousresearch.com/docs/user-guide/features/context-files)
gelesen; hermes-agent Skill und lokale configuration/project-context refs
verwendet. Separater runs-api-Referenzfile in dieser Skill-Installation fehlt;
autoritative API-Dokumentation und installierter Handler decken ihn ab.

Exakte Einstellung **skills.auto_load**, derzeit UNGESETZT. Native Unterstützung
ist nicht bloß Doku: laufende Local-Version 0.23.0, Image-ID
sha256:f9243aba9969b674a1ebb0753502e60ac3256c24f4b5bef6e66747b738eb67d9;
installierte Source-Hashes/Zeilen in ordinal7-evidence.json. Kein Git-SHA im Image
ermittelt; Image-ID plus konkrete Datei-Hashes statt erfundener Commitidentität.

- /opt/hermes/agent/skill_commands.py:983–1028 liest eine profilbezogene Liste,
  trimmt/dedupliziert Namen und rendert die vorhandenen Skill-Dateien vollständig.
  Fehlende/disabled Namen werden gewarnt/übersprungen. :913–950 dedupliziert
  innerhalb des Ladevorgangs auch aufgelöste Namen. Main und patches sind zwei
  verschiedene Skills und werden nicht miteinander verschmolzen.
- /opt/hermes/agent/system_prompt.py:317–341 lädt einmal pro Agent-Lebenszyklus;
  :763–764 fügt in den stabilen Prefix ein. Funktioniert auch für API-Agents
  (api_server.py:2214–2235), sofern Skills-Toolset vorhanden und weder
  skip_context_files noch HERMES_IGNORE_RULES aktiv. Kein LLM/skill_view-Toolcall
  zum Laden erforderlich: skill_view wird intern als Dateilader verwendet.
- skill_commands.py:353–400 listet Referenz-/Scriptpfade; Referenzinhalte werden
  nicht pauschal mitgeladen. Vorhandene Preprocessing-Hooks bleiben normaler
  Skill-Ladepfad; kein separat kopierter Prompt nötig.
- Kein Inhaltsdedup gegen beliebigen HA-Systemtext und keine Garantie, dass das
  Modell eine widersprechende USER.md-skill_view-Pflicht ignoriert. Einfach nur
  auto_load einschalten und HA-Kopie behalten würde Doppeltext erzeugen.
- config-Auflösung beim ersten Promptaufbau, keine Änderung mitten im alten
  Sessionprefix. Neue Session für Aktivierung/Skilländerungen, kein Modellreload.
  Cache-Stabilität gilt innerhalb der Session; größerer erster Prefix kann
  zusätzliches Prefill kosten. Der HA-Zeitstring hängt volatil hinten an und
  vergrößert nicht rückwirkend den stabilen Anfang. Kein Cache-Hit garantiert.
- Alternative native /api/sessions create unterstützt skills-Liste:
  gateway/session_policy.py:740–767, einmaliges eingefrorenes Session-Preload.
  Das ist kein generisches skills-Feld für jeden /v1/runs- oder Chat-Request;
  der vorhandene HA-OpenAI-Client verwendet diesen Session-Create-Pfad nicht.
  Frontmatter always/required/preload ist hierfür nicht nötig: auto_load ist die
  dokumentierte, im installierten Code belegte Operator-Einstellung.

Minimale illustrative spätere Änderung, NICHT ausgeführt:

```diff
 # group_vars/ailab_ubuntus.yml — bestehender Override nur für local
 hermes_docker_agents_config_overrides:
   local:
+    skills:
+      auto_load: [einkaufsliste, einkaufsliste-patches]
```

Native Runtime-Entsprechung nur im vorhandenen Local-Container, für spätere
gezielte Anwendung (nicht dieses Mal; kein handgeschriebenes config.yaml):

```sh
docker exec --user hermes --env HERMES_HOME=/opt/data hermes-local \
  /opt/hermes/.venv/bin/hermes config set skills.auto_load \
  '["einkaufsliste","einkaufsliste-patches"]'
```

CLI-Listenparser hermes_cli/config.py:3136 nutzt yaml.safe_load; Setter :3310.
Config bleibt /opt/data/config.yaml. Keine neue Profilebene nötig: nur diese
AI-Lab-Instanz, ihre neue API-/HA-/sonstigen Local-Sessions; nicht andere
Familienbots. Die Einstellung ist nicht speziell pro HA-Frontend gescoped.
Keinen breiten hermes-config-Rolelauf auslösen: dessen heutiger Task :874–944
schreibt über eigene YAML-Merge-Logik und notified Recreate Hermes Docker agents.
Für diesen Settingswechsel gibt es den engeren nativen CLI-Weg, neue Session
statt allgemeinem Neustart. Deklarative Quelle müsste denselben Wert erhalten,
damit der lokale Wert auch deklarativ nachvollziehbar bleibt.

Passende spätere Bereinigung nur Local/HA, ebenfalls NICHT ausgeführt:
1. USER.md:9 semantisch erhalten (beide Skills vor Aktionen aktiv), aber ergänzen:
   „Natives skills.auto_load zählt als geladen; skill_view nur bei fehlendem
   Volltext.“ Das ist eine vorgeschlagene lokale Präzisierung, keine eigenmächtige
   Aufhebung von Daniels Zwei-Skill-Vorgabe.
2. Nur HA-Subentry oben: kopierten Einkaufsskillblock entfernen; Zeile 42 ersetzen
   durch Hinweis, den nativen Local-Preload zu befolgen und nur bei tatsächlich
   fehlendem Volltext nachzuladen. HA-Voice-/Smart-Home-Sicherheit beibehalten;
   persistenter HA-Toolset-Skill bleibt unangetastet. Keine Shared-Skilländerung.

Rundengewinn realistisch begrenzen: Mit befolgtem Preload entfällt die frühere
skill_view-Entscheidungsrunde (im direkten Test R1), aber Discovery bleibt.
5→4 Modellcalls ist eine plausible Sequenz, kein gemessener Geschwindigkeitswert.
HA hat bereits Text-Preload; dort besteht kein Beleg für dieselbe eingesparte
Runde. Ein garantierter Gewinn von zwei Runden ist NICHT durch auto_load belegt.
Snapshot → Apply → finale Bestätigung sind weiterhin drei abhängige Modellrunden
in diesem beobachteten Ablauf, selbst wenn die Vorbereitung entfiele.

Die native Einstellung tools.tool_search.enabled=off würde sämtliche verfügbaren
Schemas eager exponieren, nicht nur Shopping; deshalb keine Empfehlung für diesen
engen Fix. Achtung Doku/Source-Grenze: Tool-Search-Doku behauptet bei defer:[]
„everything eager“, aber installierte tools/tool_search.py:150–162 klassifiziert
MCP auch bei leerer expliziter Liste weiter als deferred. Diese Abkürzung daher
nicht vorschlagen. Kein belegtes selektives Pinning nur der zwei Shopping-Schemas
in dieser geprüften Einstellung; vollständige Schemas auch nicht in Skilltext
kopieren. ACLs und tatsächliche Session-Namen bleiben maßgeblich.

### 7.4 Prüfung und nächste Freigabegrenze

`python3 experiments/hyperqwen/shopping-latency-2026-11-12/ordinal7-probe.py`
erneut ausführbar: ausschließlich begrenzte Read-Operationen, sanitisiert vor
SSH-Ausgabe. Verifiziert Pipeline-/Entity-/Subentry-Verknüpfung und Livekonfig.
`python3 experiments/hyperqwen/shopping-latency-2026-11-12/ordinal7-check.py`:
10 Offline-Assertions bestanden, gegen extrahierte installierte Funktionen:
Liste/Dedup, Typfehler, ignoriertes HA-Sampling, einmalige Preloadauflösung und
Gates, native HA-ID-Verknüpfung. Keine Hermes-Imports mit Usage-/State-Schreiben,
keine neuen Dependencies. Diese Fixtures belegen Quellverhalten, nicht
Instruktionsbefolgung oder Inferenzlatenz.

Empfehlung zuerst: genau Local skills.auto_load plus die beiden widersprechenden
Local-/HA-Anweisungen vereinheitlichen und die driftende HA-Kopie entfernen.
Dafür wäre eine neue konkrete Änderungsfreigabe nötig; dieser Turn war Analyse.
Kein Bedarf an Workflow-Publikation, globalem Thinking-Schalter, Modellwechsel,
Service-Neustart oder Shared-Skillpatch. Samplingempfehlungen unverändert lassen.

## Ordinal 8 — freigegebene Local-/HA-Änderung produktiv umgesetzt (13.11.2026)

Daniels ausdrückliche Freigabe: Systemprompt und Autoload ändern, Thinking so
lassen. Umsetzung 08:58–09:03 UTC, anschließend wiederholte Readbacks. Keine
Shopping-Mutation, Geräteaktion, Workflowänderung, Maintenance, Installation,
Build/Pull, Modell-/Routen-/Samplingänderung oder Commit. Ordinal-6-Kandidat nicht
aktiviert. Keine Shared-Skilldatei oder andere Profil-Memory bearbeitet.

### Tatsächliche Änderungen

1. Native Local-Einstellung über unterstützten CLI, im bestehenden Container als
   hermes mit HERMES_HOME=/opt/data:

   ```sh
   docker exec --user hermes --env HERMES_HOME=/opt/data hermes-local \
     /opt/hermes/.venv/bin/hermes config set skills.auto_load \
     '["einkaufsliste","einkaufsliste-patches"]'
   ```

   Vorher kein auto_load-Key. Der angewendete Helper liest vorhandene Einträge
   zuerst und hängt ausschließlich fehlende Zielnamen an. Hier Ergebnis exakt
   die beiden Namen. Alle übrigen semantischen Configwerte unverändert, nicht
   nur Modellwerte. Externer Hauptskill und lokales Pflicht-Overlay unverändert.
   Vor HA-Änderung echte installierte build_auto_load_prompt ausgeführt: beide
   vollständigen Dateien je einmal, missing=[], gerendert 7,755 Zeichen.

2. Nur eine exakte Regel in /opt/data/memories/USER.md geändert:
   beide Skills weiterhin vor Einkaufsaktionen erforderlich. Statt expliziter
   Pflicht zu `(skill_view)` nun:
   „Erfolgreiches natives skills.auto_load zählt als geladen; skill_view nur,
   wenn der jeweilige vollständige Skill noch nicht geladen ist.“
   Die Klauseln Profil default / nicht andere Nutzer / Hauptskill unverändert
   read-only sind erhalten. Atomarer Ersatz mit ursprünglicher UID/GID/Mode;
   Readback des gesamten Inhalts entspricht exakt dieser einen Ersetzung.

3. Aktive HA-Conversation bleibt Entry 01KVRPTJ1FPEA837PXKHHD5251,
   Subentry 01KVRPW602YV1WE2J7WSFJYNP5. Einzige Änderung in dessen Daten: prompt.
   Veralteten eingebetteten Shopping-Skillblock entfernt; Einkaufszeile lautet:

   > Einkaufslisten-Anfragen: Hermes Local lädt die kanonischen Skills
   > `einkaufsliste` und `einkaufsliste-patches` nativ vor. Befolge deren bereits
   > geladenen Volltext; nicht erneut mit `skill_view` laden. Nur wenn der
   > jeweilige Volltext fehlt, diesen Skill nachladen. Bestätige Änderungen
   > ausschließlich nach dem vom Skill verlangten verifizierten Werkzeugergebnis;
   > ohne diesen Nachweis keinen Erfolg behaupten.

   Alle anderen Promptteile einschließlich Voice-, Identitäts-, Geräte- und
   Garagenregeln erhalten. Alle anderen Entry-/Subentry-Daten, Titel, Unique-IDs,
   Optionen, Endpoint und Auth unverändert (Entry modified_at ausgenommen).

4. Deklarative Quelle ausschließlich im vorhandenen Local-Skillblock ergänzt,
   group_vars/ailab_ubuntus.yml:180–185, drei zusätzliche Zeilen:

   ```diff
        skills:
   +      auto_load:
   +        - einkaufsliste
   +        - einkaufsliste-patches
          external_dirs:
   ```

   Existierende external_dirs und alle fremden Dirty-Änderungen erhalten.
   Kein Rolelauf; keine Änderungen an Fleetdefaults. Gesamte Owning-YAML mit
   vorhandenem PyYAML auf AI Lab geparst, Duplicate-Key-Prüfung bestanden.

### Unterstützter HA-Write und konkrete Ablaufkorrektur

Vorher tatsächlichen installierten HA-/Integrationscode gelesen:
components/config/config_entries.py:320–357 definiert den Reconfigure-Kontext;
custom_components/local_openai/config_flow.py:806–842 ersetzt Subentrydaten
über async_update_and_abort. Der WS-Befehl subentries/update kann hier nur Titel,
kein prompt/data; deshalb kein missbräuchlicher WS-Datenwrite.

Native authentifizierte POSTs, Credentials nur im bestehenden ha-mcp-Prozess:
- /api/config/config_entries/subentries/flow mit
  `{handler:[ENTRY,"conversation"], subentry_id:SUB}` → bestehender Subentry,
  ausdrücklich Reconfigure, kein Create-/Discovery-Flow;
- nach Prüfung des zurückgegebenen Schemas POST /.../flow/{flow_id} mit der
  vollständigen vorherigen Subentry-Data, nur prompt ersetzt;
- Resultat `abort / reconfigure_successful`.

Wichtiges reales Schema-Verhalten: Der erste Submit setzte bei weggelassenem
llm_hass_api den Formularstandard `["assist"]`. Das war außerhalb der erlaubten
Endkonfiguration und wurde vor dem Test korrigiert: erneuter exakt gezielter
Reconfigure mit explizitem llm_hass_api=[]; die Integration entfernt diesen leeren
Key selbst (config_flow.py:822–823). Der endgültige komplette Readback hat wieder
exakt die ursprünglichen Keysets und Werte außer prompt. Keine Unterhaltung oder
Geräteaktion während dieses kurzzeitigen Defaults ausgeführt. Ein sofortiger
Datei-Read nach der Korrektur war noch vor dem verzögerten HA-Save; spätere
vollständige Readbacks zeigen die korrekte Persistenz. Nicht blind erneut senden.
Diese Besonderheit ist im zielgebundenen Apply-Helper berücksichtigt.

Die Integration lädt den betroffenen Config Entry durch ihren nativen
Update-Listener neu (__init__.py:220–225). Keine zusätzlichen Subentries in diesem
Entry verändert. Kein HA-Prozess-/Containerneustart. Hermes-Gateway benötigte
weder Reload noch Neustart; neue Session übernahm die Einstellung und USER.md.
Kein Custom Loader, Plugin oder Corepatch.

### Produktionsnachweis mit echter HA-/Local-Session

Ein einziger harmloser Text-No-op über den existierenden HA-Agenten:
POST /api/conversation/process, agent_id
conversation.local_hermes_hermes_local_ai_agent, eindeutige Prüfkennung,
explizit keine Tools, keine Listen-/Geräteaktionen, keine Memory-Schreibung;
Antwortvorgabe „PRÜFUNG OK“. Keine System-/Toolset-/Modell-Overrides.
Vorher verifiziert: vorhandener Qwen-Container lief bereits, kein Modellload nötig.

- UTC 2026-11-13 09:03:04.744 → 09:03:10.919, HTTP 200, Antwort exakt PRÜFUNG OK.
- HA conversation_id 01M7A2AV413EVGQX3141AQAT1N.
- Local session_id api-477d0c39b2ea7b15; Messages 46829,46830,46831.
- Tatsächlich gespeicherter Local-Systemprefix: 18,457 Zeichen, SHA256
  c864f683fb7f88a60675639025806626d91a0a70b08e11ece2c1888c64be458c.
  Beide vollständigen kanonischen SKILL.md-Dateien wörtlich jeweils genau einmal;
  neue USER-Regel vorhanden, alte erzwungene Reload-Regel abwesend.
- Native HA-WS conversation/chat_log/subscribe auf genau diese Testconversation
  liefert initial_state mit system/user/assistant. Tatsächlich gerenderter
  HA-Systemtext 6,138 Zeichen, SHA256
  3f4a7a93e7416054d05cb427e96a310dcb755c02fed96cd62afd4cd512a146ba.
  Neue Preload-Guidance vorhanden, kein alter Skillbody/Preload-Kopienheader.
  HA-Zeitsuffix war „Current time is 10:03:04. Today's date is 2026-11-13.“
  (lokale HA-Zeit). Kein privater Gesamtprompt exportiert.
- Somit echte installierte Promptassemblierung und neue laufende HA/Local-Session
  geprüft, nicht nur Offline-Fixture. Der Local-Prefix kommt aus state.db/
  system_prompts; der ephemeral HA-Teil separat aus dem echten HA-Chatlog.
  Kein vollständiger roher Upstream-Requestmitschnitt behauptet.
- Ein LLM-Call, **null Tools**, insbesondere kein skill_view, Shopping oder HA-Tool.
- Gateway request_id chatcmpl-b3ef05d9e02003ca: home-hermes →
  openai/Qwen3.8-27B-Instruct-AutoRound-vLLM,
  http://ailab-ubuntu.lan:9292/v1, success. 4.914 s Gatewayzeit,
  14,117 Input-/67 Outputtokens, davon 59 Reasoningtokens: Thinking weiterhin aktiv.
- HA→fertige Textantwort 6.175 s, N=1. Dies ist nur der No-op-Funktionsnachweis,
  **keine neue Shopping-Latenzmessung und kein gemessener Speedup**. STT/TTS und
  Satellitenzustellung liefen nicht durch diesen Textaufruf. Frische Session,
  bereits residierendes Modell; Kaltstart/Prefixcache-Effekt nicht qualifiziert.

### Invarianten / Readback / Checks

ordinal8-local-result.json enthält Before-Metadaten aller 22 laufenden
AI-Lab-Container. ordinal8-verification.json bestätigt dieselben IDs, Startzeiten,
Image-IDs und Mount-Hashes für alle 22, einschließlich Hermes, Qwen, Gateway und
Nachbarn. Keine Sessiondaten ersetzt; nur die native neue Testsitzung erzeugt.
HA-Container läuft weiterhin seit 2026-11-08T11:18:02.537700749Z,
ID d08a63c9d533246c32584918227756c32a91ef4f4888f0f0a0996fc96b1b6f12.
Sein historischer RestartCount 14 ist keine in diesem Turn ausgelöste Aktion.

Live-Gateway-/LlamaSwap-Datei-Hashes unverändert:
- /home/daniel/config/litellm/config.yaml:
  bc2428658ddaf130310dcfedc6a84362255ee8e38f8c7d59b84f905ac149b9f7;
- /home/daniel/config/llama-swap/config.yaml:
  d1ff77508b09a11143793a0d6c889049c4ccb6396abb8d78717096278119fe38.

Vollständiger Local-Configvergleich außerhalb skills.auto_load identisch:
Modell, Provider, Thinking/Reasoning, Sampling, Output-/Kontextlimits, Grants,
Toolsets und alle sonstigen Werte erhalten. Hauptskillhash
0d189b2133e80a7829df87df05c2c4f121bdb9c2050be836d6645ad587f9df5b;
Overlayhash 9cdc32c1971e5188bf4c6d6d00661b33a5f1895b52ec4f938f8f8e020e98972a,
vorher/nachher gleich. Kein Shared-Skill geändert.

Bevorzugte HA-Pipeline 01kvrqersdf1m8pen8635te58q, Agent, STT-/TTS-Auswahl,
prefer_local_intents und Entity-Exposure per nativer WS-Abfrage identisch zu
Ordinal7. Endpoint/Auth und übrige Subentryoptionen per Komplettvergleich gleich.
Hermes /health status=ok, Version 0.23.0. Keine Blocker im Endzustand.

Sanitisierte Hashänderungen (vollständige Originale nur geschützt auf ihren Hosts):
- Local config 4926e7ae6f6f5b12ba189308b119facd3051ac4ef793f4439d4ec3b5475b0258
  → 09787848a946ff24fa437fd05c1c88f70ec3ee505d89355692f2ad0419e6afb1;
- USER.md 1440540d3b56578b7abbc9d9e65deb4b19c8a646293e1188408fba4ecfba6f98
  → 0c8ec690f73b4c90141983687a9da80519a5229844362abb7b2a6c8d75c399ae;
- HA prompt 2b135ddd7ad552cf753357384207801382c6c04710496f239a1093c500af3b10
  → 7ce7186edf45b0c539b4fadfea16ceb454703441c9419d3c96492206c78bd01e;
  11,372 → 6,084 gespeicherte Zeichen. Nur die beschriebenen Textregionen geändert.

Ausgeführte kleine Checks:
- python3 .../ordinal8-verify.py: echter DB-Prefix, keine Tools, unveränderte
  Config-/Skill-/Gatewayhashes, alle Container-/Mount-Metadaten und HA-Pipeline.
  Wiederholt bestanden, keine weitere Inferenz.
- python3 .../ordinal8-ha.py --readback-only: nur Readback, gesamte Ziel-Entry
  außer prompt/modified_at identisch; wiederholt bestanden.
- python3 .../ordinal8-check.py: Offline-Akzeptanz/Syntax der ordinal8-Skripte,
  alle gespeicherten Produktionsnachweise konsistent; bestanden.
- python3 .../ordinal7-check.py und node scripts/shopping/test_logic.js: bestanden.
- Owning-YAML vollständig mit vorhandenem AI-Lab-PyYAML und strengem
  Duplicate-Key-Loader validiert; git diff --check group_vars/ailab_ubuntus.yml
  bestanden. Kein Install zur Validierung.

### Geschützte Backups und enger Rollback (nicht ausgeführt)

AI Lab root-only /var/backups/hermes-local-shopping-preload-ordinal8-20261113/:
config.yaml, USER.md, state.json. NUC gleicher Verzeichnisname:
ha-target-entry.json. Verzeichnisse 0700, Dateien 0600; keine Geheimnisse oder
privaten Gesamtprompts in Repo/Transcript geschrieben. Die Apply-Skripte sind
one-shot/backup-geschützt, nicht als periodische Reconciler ausführen.

Rollback nur nach erneutem Live-Read und ohne fremde Änderungen zu überschreiben:
1. HA zuerst auf alten prompt aus geschütztem Targetbackup zurückstellen, über
   denselben bekannten Subentry-Reconfigure-Flow. Sämtliche HEUTIGEN anderen
   Subentry-Daten erhalten. War llm_hass_api weiterhin abwesend, explizit []
   senden, damit kein assist-Default entsteht. Exakten Readback abwarten; kein
   .storage-Write/HA-Neustart. Backup nie auf stdout ausgeben.
2. Nur die eingefügte lokale USER-Regel exakt rückwärts ersetzen; übrige Datei,
   Owner/Mode und zwischenzeitliche neue Inhalte erhalten. Kein Vollfile-Restore.
3. Vorheriger auto_load-Key war abwesend: nativer Local-CLI
   `hermes config unset skills.auto_load` im selben Container/Home/User.
   Falls inzwischen andere Preloads ergänzt wurden, nur unsere beiden Einträge
   entfernen und die übrigen über config set erhalten. Native Readbacks prüfen.
4. Nur die drei neu eingefügten auto_load-Zeilen im vorhandenen Local-Skillblock
   der Owning-YAML zurücknehmen; kein git restore/checkout ganzer Dirty-Dateien.
5. Neue HA-Unterhaltung für den Rollback-Test; bestehende Sessionprefixe nicht
   umschreiben. Keine Gateway-/HA-/Modellneustarts zum Sessionreset erforderlich.

Aktivierung gilt für **neue** Local-/HA-Unterhaltungen. Bestehende gecachte
Systemprefixe werden absichtlich nicht mitten im Dialog verändert. Die echte
neue HA-Testconversation hat den Endzustand bereits erfolgreich übernommen.
