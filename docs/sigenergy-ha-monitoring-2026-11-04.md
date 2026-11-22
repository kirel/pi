# Sigenergy: natives HA-Monitoring, 2026-11-04

## Eigentümer und Umfang

Home Assistant auf `homelab-nuc` (Rolle `homeassistant`, `setup.yml`, Gruppe
`homelab`); persistenter Pfad `/home/nuc/config/home-assistant`.
HACS verwaltet `custom_components/sigen`. Die Konfiguration gehört dem nativen
HA-Config-Entry, nicht dem Ansible-Template `configuration.yaml`.
Die bestehende evcc-Konfiguration bleibt Quelle für dessen Endpoint und Steuerung
(`group_vars/all/config.yml`, Rolle `evcc`); diese wurde nicht verändert.
Dieser Bericht ist ein datierter Nachweis, keine zweite Default-Konfiguration.

Freigegeben war ausschließlich Installation/Monitoring. Keine Modbus-Schreibbefehle,
EMS-/Lade-/Reserveänderungen, Firmware-/HA-/HACS-/evcc-Updates oder Neustarts ausgeführt.
Keine Ansible-Ausführung, kein Commit/Push. Bestehende fremde Änderungen erhalten.

## Vorprüfung und Einrichtung

- `cat AGENTS.md`, `git status --short`, `git branch --show-current`,
  `gh auth status`: Branch `master`, GitHub-Konto `kirel`, viele fremde Änderungen.
- `gh api repos/TypQxQ/Sigenergy-Local-Modbus/releases/latest`:
  Stable `v.1.2.7.5`, Commit `b66e3042de6396205c33f3603108579b7ef73e6a`.
- HACS-Entry `01JC33VKWTW1P0NW5Y459RJX8S` bereits `loaded`;
  Repository-ID `939531992` bereits installiert, Version `v.1.2.7.5`,
  Status zunächst `pending-restart`, kein bisheriger `sigen`-Config-Entry.
  SHA256-Vergleich aller installierten Quelldateien mit dem Stable-Tag: keine Differenz.
  Deshalb kein erneuter Download und keine Quelldateiänderung.
- `GET /api/config`: HA `2026.10.4`, `RUNNING`; Container-Python `3.14.9`,
  pymodbus `3.13.1`. Stable-HACS-Mindestversion `2026.1.0`;
  auch die strengere main-README-Anforderung HA >=2026.10/Python >=3.14.2 erfüllt.
- Endpoint aus laufender `/home/nuc/config/evcc/evcc.yaml` gelesen:
  `192.168.50.188:502`, Unit `1` für Wechselrichter/DC-Lader.
- Nur gezielte FC04-Abfragen mit `ModbusTcpClient`, Timeout 4s, keine Retries/Scans:
  Unit 1 Register 30500: `SigenStor EC 10.0 TP`;
  30525: Firmware `V100R001C21SPC117` (>=SPC109); 31501: `[0]`.
  Dokumentierte Plant-Unit `247`, Register 30003: `[0]`.
- Stable-Code geprüft: `config_flow.py` testet nur Input-Register;
  `__init__.py`/`coordinator.py` starten Leseabfragen. Sämtliche Steuer-Callbacks
  verwenden `async_write_parameter`; `modbus.py` beendet diesen Pfad vor jedem
  Modbus-Schreiben, wenn `read_only` wahr ist. Kein automatisches Aktivieren von EMS.
- Native API: `POST /api/config/config_entries/flow`, Handler `sigen`;
  anschließend Plant-Formular mit `host`, `port`, `inverter_slave_ids: 1`,
  `read_only: true`, `scan_interval: 30` Sekunden ausgefüllt.
  Verfügbare Gerätetypen: neue Plant, Inverter, AC Charger, DC Charger;
  Optionen unterstützen Plant-Verbindung/Read-only/Polling, Geräte und berechnete Energie.
  Der erste Inverter/DC-Lader wird automatisch angelegt.
- Ergebnis sofort `loaded`, kein HA-Neustart erforderlich.
- Fünf zunächst aktivierte Steuerentitäten über `config/entity_registry/update`
  auf `disabled_by: user` gesetzt: beide DC-Ladeleistungsgrenzen, Alarm-Quittierung,
  DC-Ladestart und DC-Ladestopp. Keine davon betätigt.

API-Authentifizierung ausschließlich im NUC-Prozess aus vorhandener autorisierter
ha-mcp-Konfiguration konsumiert, Übergabe an Containerprozess über stdin;
keine Token in Argumenten, Dateien, Ausgabe oder diesem Bericht.

## Ergebnis und Tests

- Domain `sigen`, Version `1.2.7.5`, Entry `01M6KSNGXQJEJMQXGRKM9TYQTF`.
- `config_entries/get`: HACS und Sigen `loaded`.
- Persistierter Entry: Plant Unit `247`, Inverter Unit `1`, DC-Lader via Unit `1`,
  Host `192.168.50.188`, Port `502`, `read_only: true`, `scan_interval: 30`.
- `config/device_registry/list`: 6 Geräte: Plant, Wechselrichter, PV1/PV2/PV3, DC-Lader.
- `config/entity_registry/list`: 283 registriert, 89 aktiviert;
  **keine aktivierten switch/select/number/button-Entitäten dieser Integration**.
- `GET /api/states`: keine aktivierten Sigen-Sensoren unknown/unavailable.
  Beispiele:

  | Entity | Beobachtung |
  |---|---|
  | `sensor.sigen_plant_grid_active_power` | 0.534 -> 0.523 kW, weitere frische Polls bis 0.511 kW um 17:31:22 UTC |
  | `sensor.sigen_plant_pv_power` | 0 kW |
  | `sensor.sigen_plant_battery_state_of_charge` | 0 % |
  | `sensor.sigen_plant_battery_power` | 0 kW |
  | `sensor.sigen_inverter_dc_charger_output_power` | 0 kW |
  | `sensor.sigen_inverter_dc_charger_vehicle_soc` | 52 % |

  Unveränderte Messwerte erzeugen nicht zwingend neue HA-State-Zeitstempel.
  Zusätzliche direkte FC04-Lesung um 17:30:21 UTC bestätigt Plant 30014 `[0]`,
  30037 `[0,0]`, Inverter 31035 `[0,0]`, 31501 `[0]`.
  Plant EMS-Status 30003 bleibt `[0]`.
- evcc `GET http://localhost:7070/api/state`: `fatal: null`, Grid 519 W,
  PV 0 W, Batterie 0 %, 0 W, Kapazität 9.04 kWh; passend zu HA.
  EVDC `smart`, MaxCurrent/effectiveMaxCurrent 18 A; Wärmepumpe `off`, 16 A.
  Vorher-/Nachher-Snapshot aller erfassten Einstellungen und SHA256 der evcc.yaml
  exakt gleich (inklusive Batterieparameter, Ladegrenzen, Plan und Priorität).
- `docker inspect evcc homeassistant`: beide running; Startzeiten unverändert:
  evcc `2026-11-01T18:23:28.356360936Z`, HA `2026-11-04T04:05:39.577533405Z`.
- `docker logs --since 2026-11-04T17:25:00Z homeassistant`:
  0 Sigen-ERRORs; evcc im selben Fenster keine Warn-/Fehler-/Modbusmeldungen.

## Warnungen und Grenzen

Beim ersten Sensoraufbau meldet Stable fehlende `pv_string_power`-Quellentitäten
für berechnete PV-String-Tages-/Gesamtenergien; diese Zusatzentitäten werden
übersprungen. Die normalen Leistungssensoren sind verfügbar.
SoC 0 % ist durch unabhängige evcc-Messung und direkten Registerwert bestätigt.
HACS hatte vor Einrichtung einen Neustarthinweis; tatsächlicher Config-Entry und
Monitoring sind ohne Neustart geladen. Kein Belastungs-, Lade- oder Schreibtest;
keine Aussage über langfristige Stabilität oder Messwerte bei PV-/Ladebetrieb.

## Geänderte Dateien und Rollback

Im Repository ausschließlich dieser Bericht. Auf dem NUC änderte HA selbst:

- `/home/nuc/config/home-assistant/.storage/core.config_entries`
- `/home/nuc/config/home-assistant/.storage/core.device_registry`
- `/home/nuc/config/home-assistant/.storage/core.entity_registry`

Normale Recorder-/Logschreibvorgänge laufen weiter. Komponentenquellen und YAML
unverändert. Vollständige Vorher-Sicherung der betroffenen Registries, HACS-State
und vorhandenen Komponente (Verzeichnis 0700):
`/home/nuc/backups/sigen-monitoring-20261104T172817Z`.
Darin `evcc-before.json` und `evcc-after.json`: gefilterte Einstellungen ohne Secrets.
Ein voriger unvollständiger Sicherungsversuch unter
`/home/nuc/backups/sigen-monitoring-20261104T172755Z` ist nicht der Rollback-Stand.

Bevorzugter Rollback: ausschließlich Entry `01M6KSNGXQJEJMQXGRKM9TYQTF` über
HA Geräte & Dienste entfernen (oder `DELETE /api/config/config_entries/entry/…`).
Die zuvor vorhandene HACS-Installation bleibt bestehen. Registries nicht live
überschreiben. Eine vollständige Datei-Wiederherstellung aus `storage/` erfordert
separat geplanten HA-Stopp und Abgleich späterer Änderungen; sie ist kein nötiger
Schritt dieses Rollbacks.

## Nachtrag: natives Energy-Dashboard, 18:10 UTC

Auf ausdrücklichen Wunsch die bisherige evcc-PV-Zuordnung ersetzt und Sigenergy
für Netz, PV und Batterie hinterlegt. Quelle bleibt die native HA-Energy-Konfiguration;
keine YAML-/Komponentenänderung. Vorher-Sicherung:
`/home/nuc/backups/sigen-energy-20261104T181044Z` (`energy-before.json`,
`energy.storage-before`), Ergebnis `energy-after.json`.

- Netzbezug/-einspeisung: `sensor.sigen_plant_total_imported_energy` /
  `sensor.sigen_plant_total_exported_energy`; Leistung `sensor.sigen_plant_grid_active_power`.
- PV: `sensor.sigen_plant_total_pv_generation`, Leistung `sensor.sigen_plant_pv_power`.
- Batterieentladung/-ladung: `sensor.sigen_plant_total_discharged_energy_of_the_ess` /
  `sensor.sigen_plant_total_charged_energy_of_the_ess`;
  SoC `sensor.sigen_plant_battery_state_of_charge`.
- Batterieleistung über native `power_config.stat_rate_inverted` aus
  `sensor.sigen_plant_battery_power`: Sigenergy meldet Laden positiv, HA erwartet
  Entladen positiv. HA erzeugt `sensor.sigen_plant_battery_power_inverted` selbst.

Alle fünf Energie-Gesamtzähler haben `device_class: energy`, `state_class: total`,
Einheit MWh und bereits Recorder-Statistiken mit `has_sum: true`. Keine Tageszähler
oder Leistungsintegrale nötig. Keine Preise/Tarife geraten oder hinzugefügt.
`energy/save_prefs` erfolgreich, anschließendes `energy/get_prefs` exakt gleich;
`energy/validate`: alle drei Quellen ohne Fehler (`[[], [], []]`). Persistenz in
`/home/nuc/config/home-assistant/.storage/energy` bestätigt; invertierter
Leistungssensor verfügbar. Keine Geräteverbraucher hinzugefügt.

Rollback per `energy/save_prefs` mit Inhalt von `energy-before.json`; nicht die
Storage-Datei im laufenden Betrieb überschreiben. Historische Recorder-Daten der
bisherigen evcc-Entitäten bleiben erhalten. Neue Diagrammdaten bauen sich anhand
vorhandener/neuer Statistikintervalle auf; keine Historie umgeschrieben und kein
Neustart durchgeführt. Browserdarstellung wurde nicht geprüft.
