# Haustür-Gong – Teststand 2026-11-13

Live eingerichtet über `POST /api/config/script/config/haustuer_klingel_gong`
und `POST /api/config/automation/config/haustuer_klingel_gong`.
Native Config-API validiert und lädt die betroffenen Konfigurationen neu; kein Neustart.
`config.json` ist der verwendete Payload, `readback.json` der native GET-Readback.

- `script.haustuer_klingel_gong`: verfügbar, `off` = bereit, `current: 0`.
- `automation.haustur_klingel_gong`: aktiviert (`on`).
- Exakt `binary_sensor.reolink_video_doorbell_poe_w_besucher`, `off` → `on`.
- Drei einzelne parallele `music_assistant.play_announcement`-Aufrufe:
  `media_player.wohnzimmer` (Nest Hub), `media_player.badezimmer`,
  `media_player.picoreplayer` (Kinderschlafzimmer laut Auftrag).
  Registry für alle: Plattform `music_assistant`; keine Gruppen.
  Wohnzimmer verwendet die direkte MA-Player-Entity statt zusätzlicher
  Cast-/MA-Dashboard-Entities. Zimmerzuordnung des piCorePlayer nicht physisch geprüft.
- Zeitbedingung im Skript: 08:00 inklusive, 19:00 exklusive.
  HA-Zeitzone live `Europe/Berlin`. Keine zusätzliche Schlafregel.
- Lautstärke 30, `use_pre_announce: false`, `single`, 8 Sekunden Pause nach
  Abschluss der parallelen Aktionen. Einzelne Fehler werden fortgesetzt;
  `unknown`/`unavailable` je Player übersprungen.

Audio: finale vom Benutzer gelieferte MP3 unverändert kopiert, keine Verarbeitung
oder Neukodierung. Provisorische WAV bleibt unreferenziert erhalten.

- HA-Pfad: `/config/www/sounds/haustuer-dingdong.mp3`
- Host-Pfad: `/home/nuc/config/home-assistant/www/sounds/haustuer-dingdong.mp3`
- URL: <http://192.168.50.5:8123/local/sounds/haustuer-dingdong.mp3>
- 57.120 Bytes, MP3, 2,856 Sekunden (ffprobe)
- SHA256: `e23d828fb04f6ebf8aba80b828017f4a867df6183217abe44dd77fd67989cba9`

Finaler Austausch: nativer REST-GET liefert direkt das Skriptobjekt (kein MCP-
Wrapper). Gegen bisherigen Payload verglichen, vor dem Schreiben erneut gehasht;
nur drei verschachtelte URL-Felder geändert. Vorher-/Nachher-Hashes im Readback.
Automation vor/nach identisch. Keine Skript-/Automationsausführung.

Prüfungen:

```sh
bash experiments/doorbell-gong/check.sh
ssh root@192.168.50.5 'docker exec music-assistant-server ffprobe -v error -show_entries format=duration -of json http://192.168.50.5:8123/local/sounds/haustuer-dingdong.mp3'
sha256sum experiments/doorbell-gong/haustuer-dingdong.mp3
```

Native isolierte HA-Engine: Zeitgrenzen 07:59:59/08:00:00/18:59:59/19:00:00,
sechs unknown/unavailable-Fälle, drei einzelne Servicefehler und `single` während
Cooldown bestanden. Alle Announcement-Dienste dabei lokal gestubbt.
Native `POST /api/config/core/check_config`: `valid`, keine Fehler/Warnungen.
GET-Konfigurationen stimmen exakt mit Payload überein. Bestehende Push-Automation
`1793632429014` vor/nach identisch und weiterhin aktiviert. Reolink Chime unberührt.
HTTP-Abruf direkt aus MA: 200, `audio/mpeg`, exakt 57.120 Bytes und SHA256 identisch.
ffprobe der HTTP-URL bestätigt MP3 und 2,856 Sekunden.

Kein Klingelereignis wiederholt, kein Skript live ausgeführt: Prüfung erfolgte
innerhalb des erlaubten Zeitfensters (16:04 Europe/Berlin), daher auch kein
Live-Test des Ruhezeit-Zweigs. Hörbarkeit, Wiedergabe/Unterbrechung/Wiederaufnahme
auf echten Playern und End-to-End-Klingeln bleiben Daniels Test.
Test: tagsüber Skript in HA ausführen oder tatsächlich klingeln.
