# WanGP / ComfyUI – Update und gezielte Image-Bereinigung, 05.12.2026

Beide Dienste aktualisiert, nacheinander mit vorhandenen Modellen gerendert und erst danach bereinigt. Keine neuen Backup-Archive oder Docker-Commits. Bestehende Backup-Dateien unangetastet. Keine Phone-Backup-Dienste geändert, keine Nachrichten versendet, kein Commit/Push. Arbeit im vorhandenen Pi-Checkout auf `master`; fremde Änderungen erhalten.

## Versionen und Zielauswahl

- **WanGP 19.25 → 20.41**: `0e0a06f636e8ecfe290250d32a0f0aa50fa016b5` → `5c3d1d9eff572128397cd26bcc5d6adaca38549a`.
- **ComfyUI 0.44.0 → 0.47.0**: `2c75dc1b379a59e0880619d029607af5169a62ef` → `4ff9e8438fef74e5953a852e9ce22b738f0c837a`.

ComfyUI verwendet das jüngste stabile GitHub-Release [v0.47.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.47.0). WanGPs GitHub-Releases betreffen überwiegend den Windows-Manager. Der **offizielle Installer-Katalog** weist 20.41 und den verwendeten Commit als `Latest` aus: [Katalogindex](https://github.com/deepbeepmeep/WanGP/blob/manager-catalog/index.json), [Build-Seite](https://github.com/deepbeepmeep/WanGP/blob/manager-catalog/pages/2f2832963b1dd44a5aef3188fb317e2f8bde717a83f8982ae4fcfe5dc15a2096.json). Die abgefragte Liste liegt in `wan-official-builds.json`. Kein willkürlicher Nightly-Pin.

[WanGP-Änderungen](https://github.com/deepbeepmeep/WanGP/compare/0e0a06f636e8ecfe290250d32a0f0aa50fa016b5...5c3d1d9eff572128397cd26bcc5d6adaca38549a), [ComfyUI-Änderungen](https://github.com/Comfy-Org/ComfyUI/compare/v0.44.0...v0.47.0). WanGP ergänzt unter anderem SVG-Galerie/Vectorizer und weitere Modell-/Beschleunigerprofile. Diese Software-Unterstützung ist **kein Nachweis installierter Gewichte**; neue Modelle, LoRAs oder Custom Nodes wurden nicht heruntergeladen oder aktualisiert.

## Vorgehen, Eigentümerschaft und Laufzeit

Echter Hostzugang `daniel@192.168.50.10`, Hostname `ailab-ubuntu`, `sudo -n true` erfolgreich. AGENTS, Inventory, Rollen/Overrides, Git-Status und aktive Prozesse geprüft; keine konkurrierende Wartung an diesen Diensten festgestellt. Vor jedem Wechsel WanGPs echte MCP-/WebUI-Queue (`wangp_session/list_queue`, einschließlich UI-Aufträgen) und ComfyUI `/queue` geprüft: leer. GPU2-Aktivität bestand außerdem aus bestehenden Wolf-/CAD-Prozessen, nicht aus einem Medien-Render. Diese Prozesse und GPU0/1 nicht verändert.

Die Images wurden bei weiterlaufenden Diensten vorbereitet. Grundlage waren die tatsächlichen bisherigen Arbeitsimages; nur die neuen Upstream-Anforderungen wurden ergänzt. Kein vollständiger CUDA-/Torch-Neuaufbau. Kein `docker commit`, kein Source-/Daten-Tar. Lediglich zusätzliche Tags für die vorherigen Arbeitsimages und eine kleine Textdatei mit der bereits vorhandenen verwalteten WanGP-Dockerfile-/Entrypoint-Differenz.

- WanGP: `/opt/venv/bin/python`, **Python 3.11.14**, **Torch 2.10.0+cu130**, unverändert. SM120, SageAttention, LightX2V und GGUF-Imports sowie NVFP4-SM120-Operator geprüft.
- ComfyUI: `/usr/bin/python3`, **Python 3.13.14**, **Torch 2.13.0+cu130**, unverändert.
- ComfyUI-Frontend **1.57.6 → 1.59.15**, Kitchen **0.2.40 → 0.2.42**, Templates **0.11.101 → 0.11.123**, Docs **0.5.16 → 0.5.18**. WanGP aktualisiert Decord auf **0.6.0+wheeltag**, Kaldifst **1.8.0 → 1.9.0**, ergänzt Zyphra-Textnorm **0.2.0**. Details in `dependency-delta.json`. Keine vermeintlichen Änderungen aus doppelten Distributionen in verschiedenen Python-Suchpfaden gezählt.

Nur die vorhandenen Ansible-Container-Tasks der beiden Rollen separat angewendet. WanGP zuerst, echter Render erfolgreich, dann ComfyUI. Keine breite Rolle/Playbook-Anwendung und keine fremden Services neu gestartet. Bind-Mounts, persönliche Konfiguration, Workflows, Plugins, Modelle und Ausgaben erhalten. WanGPs getrackte verwaltete Änderungen sauber rückwärts angewendet und nach regulärem Checkout wieder aufgebracht; kein Reset/Clean/Force. ComfyUI-Quellbaum vor und nach Checkout sauber; Host-sudo nur für bestehende root-eigene Quellverzeichnisse verwendet.

Konfiguration nachgezogen:

- `roles/wan2gp/defaults/main.yml`: neuer exakter Source-Pin.
- `roles/comfyui/defaults/main.yml`: geprüftes lokales Wartungsimage `local/comfyui:update-20261205` statt zuvor driftendem Registry-Default.
- `roles/comfyui/tasks/main.yml`: lokale Images nicht aus einer Registry ziehen. Der bestehende Image-Parameter steuert weiterhin die Auswahl; keine neue Umschaltvariable.

ComfyUI verwaltet seine Quellen weiterhin als persistentes Git-Checkout, jetzt auf dem stabilen Tag; die Rolle übernimmt keine automatische Source-Aktualisierung. Das lokale Wartungsimage ist auf AI Lab vorhanden. Seine Build-Datei und Anforderungen liegen unter `/home/daniel/media-update-20261205/comfy-build/`; ein neuer Host benötigt dieses lokale Image bzw. einen expliziten Build daraus. Die benötigte Ausgangsversion bleibt als neuester Rollback erhalten.

Aktuelle Images:

- WanGP `local/wan2gp:latest` / `local/wan2gp:update-20261205`: `sha256:cd5c05d2b2ae1244c0d96f5465050a1e9859758cf6d5925e96865b62d438be24`.
- ComfyUI `local/comfyui:update-20261205`: `sha256:0849179220bb753d19f205b4687bb6d503e574cb826e3bf557f55674a9dcd5d6`.

## Reale Funktionstests

**WanGP:** MCP-Discovery/Modelldefaults erreichbar. Job `4f5340754e144f459d685074cac45da8`: `done: true`, `success: true`, `errors: []`, eine erfolgreiche Aufgabe. Vorhandenes Z-Image Turbo INT8, 512×512, Seed 20261205, 8 angeforderte Schritte. Ausgabe `/home/daniel/wan2gp/app/outputs/update-smoke-20261205-wan.jpg`, Containerpfad `/workspace/outputs/update-smoke-20261205-wan.jpg`. JPEG mit Pillow dekodiert/verifiziert und visuell geprüft; lokale Kopie `wan-zimage.jpg`. Jobbeleg `wan-smoke-job.json`.

**ComfyUI:** `/system_stats` meldet 0.47.0 mit passenden Paketanforderungen, `/object_info` erfolgreich. Prompt/History `b5fff1da-0d15-4f88-b4ee-1732b2276701`: `node_errors: {}`, `status_str: success`, `completed: true`. Vorhandenes **Z-Image Turbo NVFP4**, Qwen3-4B-Textencoder und ae-VAE, 256×256, 8 Schritte, Seed 20261205; Log: **14,58 Sekunden**. Ausgabe `/home/daniel/comfyui/storage/ComfyUI/output/update-smoke-20261205-nvfp4_00001_.png`. PNG dekodiert und visuell geprüft; lokale Kopie `comfy-nvfp4.png`. History `comfy-smoke-history.json`.

Beide Render seriell, ausschließlich auf **GPU2**, RTX 5060 Ti, UUID `GPU-070fdafb-63c8-9e3e-635e-9c29ba36f82f`. Docker DeviceRequests und echte CUDA-Sicht geprüft. Anschließend ComfyUI-Testmodelle über dessen normale `/free`-API bei leerer Queue freigegeben, um Wolf/CAD wieder VRAM zu lassen. Keine Modell-Dateien gelöscht.

Beide Container laufen; kein Docker-Healthcheck konfiguriert, daher kein erfundenes `healthy`. Keine Tracebacks, Custom-Node-Importfehler oder `ModuleNotFoundError` im neuen Start. WanGP `pip check`: **No broken requirements found.** ComfyUI behält die zuvor dokumentierte Warnung: `py-build-cmake 0.5.0` verlangt `pyproject-metadata~=0.9.1`, installiert ist `0.12.1`. Die beteiligten Pakete wurden nicht verändert. Optionales Flash-Attention/NUMA-/Cache-Warnungen bleiben; sie verhinderten den getesteten NVFP4-Pfad nicht.

Erneute Container-Abgleiche mit den aktuellen Rollenparametern: WanGP `ok=3 changed=0 failed=0`, ComfyUI `ok=2 changed=0 failed=0`. `setup.yml --syntax-check` und `git diff --check` erfolgreich. Bestehende Inventarwarnungen zu `virtualhere`/`mic_satellites` bleiben.

## Bereinigung – ausschließlich nach beiden erfolgreichen Rendern

**0 zusätzliche gestoppte Container**, **1 eindeutig veraltetes benanntes Image** entfernt:

`local/wan2gp:rollback-20261006`, ID `sha256:0a038edc439bad5835c0724d4d1119c3efa2d16053476404155260416e18fbe3`.

Unmittelbar vor `docker image rm <exakter Tag>` erneut alle Container-Referenzen und Image-Abstammungen geprüft: keine Container-Referenz, keine davon abgeleiteten vorhandenen Images, keine aktive deklarative Referenz in den owning Rollen/Overrides/Skripten. Kein Force, keine Volumes, kein globaler Prune und kein Build-Cache-Prune. Docker entfernte zum Image gehörende nicht mehr benötigte Schichten automatisch.

Gemessen mit Docker Engine `/system/df` sowie `statvfs`, jeweils nach `sync`:

- Docker-Imageschichten: **182.597.179.790 → 172.220.263.408 Byte**, Differenz **10.376.916.382 Byte** (9,66 GiB).
- Tatsächlich freier Dateisystemplatz: **143.091.531.776 → 153.738.829.824 Byte**, Zunahme **10.647.298.048 Byte** (9,92 GiB) im Messintervall. Dateisystem-/Docker-Werte sind unterschiedliche Messgrößen; laufende Nachbardienste können die Dateisystemdifferenz geringfügig beeinflussen.

`cleanup-result.json` enthält exakten Befehlseffekt, Image-ID, Schicht-Löschmeldungen und Messzeitpunkte. `cleanup-audit.json` erklärt die bewusst übersprungenen Kandidaten:

- ältere WanGP-Images `5bc5ba1cc47a` (Oktober/November-Tags) liefern Basisschichten der aktuellen Arbeits-/Rollback-Images;
- ComfyUI `48e97fe5d669` ebenso;
- Registry-Basis `yanwk/comfyui-boot:cu130-slim`, unbekannte/ungenutzte fremde Images und alle fremden gestoppten Container bleiben erhalten.

Neueste Rollbacks bleiben vorhanden: `local/wan2gp:rollback-20261205` → `174b5a942f55…`, `local/comfyui:rollback-20261205` → `dea5233fd153…`. Alte Git-Revisionen bleiben lokal erreichbar. Wiederherstellung ist weiterhin über echten Hostzugang möglich: alte reguläre Checkouts plus erhaltene verwaltete WanGP-Differenz und jeweiliges Rollback-Image; keine Rücksetzung war nötig.

## Nachprüfung und Grenzen

**Alle 37 anderen Container** einschließlich bestehender gestoppter Container haben identische IDs, Images, Status und Startzeiten (`containers-before.txt` / `containers-after.txt`). GPU0/1 bleiben mit Inkling/LLM/ASR/TTS unverändert belegt; keine Host-/Treiber-/anderen Stack-Upgrades. Queues nach Tests und Bereinigung leer. API-/MCP-Funktion nach Bereinigung erhalten.

Keine Video-, Audio-, 3D-, Upscaler-, Showrunner- oder vollständigen Custom-Node-Workflows gerendert. Das ist eine reale Qualifizierung der beiden vorhandenen Bildpfade, keine pauschale Funktionsgarantie für alle neuen Modellfamilien. Große Downloads, neue Modelle, persönliche Medien und Backup-Dateien waren nicht Teil der Bereinigung.
