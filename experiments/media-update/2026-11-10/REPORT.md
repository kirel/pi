# WanGP und ComfyUI – reales Update, 10.11.2026

Beide Dienste aktualisiert und mit vorhandenen Modellen erfolgreich geprüft. Nur diese Dienste wurden neu erstellt. Keine Modelle oder Custom Nodes aktualisiert; Workflows, persönliche Plugins, Einstellungen und Ausgaben erhalten. Git-Arbeitszweig `master`; fremde Änderungen einschließlich der bestehenden ComfyUI-SSH-Anpassung erhalten.

## Versionen und Quellen

- WanGP **17.17**, `6479db36bdc2619a904a852bba9c2d78e1a83f82` → **19.25**, `0e0a06f636e8ecfe290250d32a0f0aa50fa016b5`. Deklarativer Pin in `roles/wan2gp/defaults/main.yml` aktualisiert.
- ComfyUI **0.41.0**, `5cc4b870094c89090db54bd8d12649dcaf89f2ba` → stabiles Release **0.44.0**, `2c75dc1b379a59e0880619d029607af5169a62ef`. Persistentes Git-Checkout auf diesem Tag; sauberer Quellbaum.
- WanGP besitzt hier keine vergleichbaren stabilen Anwendungstags: die neuesten GitHub-Releases betreffen den experimentellen Windows-Manager. Daher Anwendungsversion 19.25 aus der veröffentlichten Release-Linie gewählt. Aktuelles `main` meldete schon 19.28; README-Zeitstempel/Versionen waren uneinheitlich. Maßgeblich ist der oben gepinnte und gestartete Commit, nicht der aktuelle README-Kopf.

Exakte Deltas: [WanGP-Vergleich](https://github.com/deepbeepmeep/WanGP/compare/6479db36bdc2619a904a852bba9c2d78e1a83f82...0e0a06f636e8ecfe290250d32a0f0aa50fa016b5), [WanGP-Zielhinweise](https://github.com/deepbeepmeep/WanGP/blob/0e0a06f636e8ecfe290250d32a0f0aa50fa016b5/README.md), [historischer Changelog](https://github.com/deepbeepmeep/WanGP/blob/0e0a06f636e8ecfe290250d32a0f0aa50fa016b5/docs/CHANGELOG.md), [ComfyUI-Vergleich ab installiertem Commit](https://github.com/Comfy-Org/ComfyUI/compare/5cc4b870094c89090db54bd8d12649dcaf89f2ba...v0.44.0), [Release 0.44](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.44.0).

## Was gegenüber den alten Ständen hinzugekommen ist

**WanGP:** Showrunner zur Planung und Montage mehrerer Shots, Draft/Final und Produktions-ZIP; Viggle Remake für Video-Neugestaltung mit erhaltenem Timing/Ton. H3 HyperFlow Flash mit 4/6/8 Schritten, H3-Image-pDMD mit 2/4 Schritten und Regenerate-Detailpass. NitroFusion2-Z-Image-Profile mit 1–4 Schritten; RelayVSR x2/x4 und TaoMate-FVSR Face Refiner. Neue Welt-/3D-Funktionen und zusätzliche Modellfamilien wie Flux 3 Klein/MOSS. VAE-Optimierungen für LTX, Wan und HunyuanVideo laut Upstream; dessen Geschwindigkeitsangaben sind keine Messungen auf Daniels GPU.

**ComfyUI:** Unterstützung für H3-Latent-Upscaler, Sol-H3-VAE und H3-Kontextfenster; PH3Image; einstellbarer VAE-Compute-Datentyp; ProRes und wählbares Chroma-Subsampling bei Videoausgabe. Korrekturen an FP8 mit dynamischem VRAM, Modell-Prefetch und Textgenerierung; neue Frontend-/Template-/Kernel-Versionen. Partner-Nodes (z.B. H3 Max) sind API-Integrationen mit eigener Authentifizierung, keine lokal installierten Modelle.

Das bezeichnet Software-Unterstützung. Keine neuen Gewichte/LoRAs heruntergeladen, keine neuen Funktionen eingerichtet. Vorhandene H3/LTX/Flux-Gewichte sind kein Beleg für die Ausführbarkeit aller neuen Varianten. Ausschließlich die unten beschriebenen Z-Image-Bildpfade wurden gerendert. WanGP bleibt im bisherigen **MCP-v2/async-Modus**, nicht GUI-Modus; Showrunner/Deepy wurden nicht aktiviert oder getestet.

## Ausführung und Laufzeit

Echter SSH-Hostzugang zu `daniel@192.168.50.10`, Hostname `ailab-ubuntu`, `sudo -n true` erfolgreich. Damit unabhängige Wiederherstellung außerhalb der Container möglich. Vor jedem Wechsel beide Queues geprüft: leer.

Images und Abhängigkeiten bei weiterlaufenden Diensten vorbereitet. Die WanGP-Rolle wurde für die Vorbereitung ihrer Docker-Build-Dateien verwendet. Downloads im normalen Buildnetz stockten; Hostnetz funktionierte. Ein vollständiger WanGP-Neubau wurde vor dem Dienstwechsel abgebrochen; stattdessen wurden die Zielanforderungen auf das vorhandene, kompatible Image installiert. Torch/CUDA und Beschleuniger mussten nicht erneuert werden. Images:

- WanGP `local/wan2gp:latest` und `local/wan2gp:update-20261110`, SHA `174b5a942f55f50f184e74dc47a96f80af6c904967dffcff87f5864a28b8318b`.
- ComfyUI Wartungsimage `local/comfyui:update-20261110`, SHA `dea5233fd15394a9e5a01a71c063947a01de9e0ee8c454f82bf2f5f9ad5653f9`, auf Snapshot des laufenden Images aufgebaut. Die normale Rolle verwendet weiterhin `yanwk/comfyui-boot:cu130-slim`; ein späterer regulärer Rollenlauf kann dieses Wartungsimage ersetzen und installiert die Anforderungen über das vorhandene pre-start-Skript erneut.

Nur die jeweiligen vorhandenen Ansible-Container-Tasks angewendet: `cutover-final.log`. Abschließende Wiederholung: `idempotence-final.log`. ComfyUI benötigte `count: 0` bei der GPU-Anforderung, weil Docker den ausgelassenen Wert so normalisiert und die Rolle andernfalls unnötig neu erstellt. Diese eine Zeile in der Rolle ergänzt.

WanGP: tatsächlicher Interpreter `/opt/venv/bin/python`, Python **3.11.14**, Torch **2.10.0+cu130**. ComfyUI: `/usr/bin/python3`, Python **3.13.14**, Torch **2.13.0+cu130**. Beide unverändert. Tatsächliche Paketänderungen vollständig in `dependency-delta.txt`, vorher/nachher in den `*-pip-*.txt`. ComfyUI-Frontend **1.55.17 → 1.57.6** (Anforderung des tatsächlichen Tags), Kitchen **0.2.38 → 0.2.40**, Aimdo **0.5.6 → 0.6.0**. Native Rollenabhängigkeiten ergänzt: Rotary **0.9.2**, Kornia auf vorgesehenen Pin **0.8.2** zurückgeführt; damit SeedVR2-Importfehler behoben, ohne Custom-Node-Update.

## Tatsächliche Prüfungen

- Beide Container `running`; kein Docker-Healthcheck definiert. Funktionsnachweise daher API und Render statt erfundenem `healthy`.
- ComfyUI `/system_stats`, `/object_info` HTTP 200, passende Paketanforderungen; JSON-Belege vorhanden. `/queue`: `{"queue_running": [], "queue_pending": []}`.
- WanGP MCP `wangp_model(z_image, defaults)` erfolgreich; `wangp_session(list_queue)` abschließend `total_count: 0`. SM120-, SageAttention-, LightX2V- und GGUF-Kernel-Imports sowie beide NVFP4-SM120-Operator-Schemata geprüft: `SM120 acceleration imports/operators OK`.
- WanGP Job **7a5c770551cd4d629864067e2d47a761**: `done: true`, `success: true`, `successful_tasks: 1`, `failed_tasks: 0`, `errors: []`. Vorhandenes Z-Image Turbo INT8, 512×512, Seed 20261110, 8 angeforderte Schritte; Modell führte 7 Denoising-Iterationen aus. Gesamte Jobdauer ca. **14,59 s**. Ausgabe Host: `/home/daniel/wan2gp/app/outputs/update-smoke-20261110-wan.jpg`; Container: `/workspace/outputs/update-smoke-20261110-wan.jpg`. JPEG dekodiert und visuell geprüft, lokal `wan-zimage.jpg`.
- Letzter ComfyUI-Test **f52c5d7f-9bc6-42f9-9665-49afd6ed992d**: History `status_str: success`, `completed: true`, `node_errors: {}`. Vorhandenes `z_image_turbo_nvfp4.safetensors` mit Qwen3-4B/ae-VAE, 256×256, 8 Schritte, Seed 20261110; **6,16 s**. Ausgabe `/home/daniel/comfyui/storage/ComfyUI/output/update-smoke-20261110-nvfp4_00003_.png`. Vorherige erfolgreiche Smoke-Ausgaben bleiben erhalten. Erste Ausgabe lokal `comfy-nvfp4.png` visuell geprüft; alle PNGs dekodierbar.
- Render liefen seriell. Keine neuen Modellgewichte. Keine anderen Container neu gestartet: **20 Nachbarn mit identischen IDs und Startzeiten**, einschließlich aller LLM-/ASR-/TTS-Container. Belege `containers-before.txt`/`containers-after.txt`.
- Docker DeviceRequests und Inferenzlogs zeigen ausschließlich **GPU-070fdafb-63c8-9e3e-635e-9c29ba36f82f**, RTX 5060 Ti, physisch GPU2. GPU0/1 RTX 3090 unverändert bei 18068/18993 MiB beobachtet.
- `git diff --check` und `setup.yml --syntax-check` erfolgreich. Bestehende Inventarwarnungen: unbesetzte Gruppen `virtualhere`, `mic_satellites`.

## Grenzen und verbleibende Warnungen

`pip check` ist weiterhin nicht sauber, bereits vor dem Update: WanGP `decord 0.6.0 is not supported on this platform`; ComfyUI `py-build-cmake 0.5.0` verlangt `pyproject-metadata~=0.9.1`, installiert ist `0.12.1`. Nicht für die Bildtests relevant, aber keine pauschale Kompatibilitätsfreigabe für alle Video-/Custom-Node-Pfade. ComfyUI meldet weiterhin Cache-Berechtigungs-/NUMA-Warnungen (`get_mempolicy: Operation not permitted`); keine Custom-Node-Importfehler im letzten Start. Keine Langvideo-, Upscaler-, Audio-, Showrunner- oder 3D-Tests.

## Wiederherstellung

Auf dem echten Host unter `/home/daniel/media-update-20261110/`: `wan-source.tgz` und `comfy-source.tgz` (alle alten getrackten Dateien), `wan-managed.patch`, alte/neue Paketlisten, Build-Dateien und Logs. Modelle, Nutzerkonfigurationen und Ausgaben liegen weiterhin in ihren ursprünglichen Bind-Mounts. Rollback-Images: `local/wan2gp:rollback-20261110` und `local/comfyui:rollback-20261110`. Kein Image entfernt. Vor Wiederherstellung wieder beide Queues prüfen.

Für WanGP aktuelle verwaltete Dockerfile/entrypoint-Differenz sichern und rückwärts anwenden, regulär den alten Commit auschecken und die gesicherten alten Dateien aus dem Tar wiederherstellen; persönliche ungetrackte Verzeichnisse erhalten. Für ComfyUI den alten Commit mit Host-sudo auschecken (einzelne Quellverzeichnisse gehören root). Anschließend ausschließlich die gespeicherten Container-Tasks `media-update-cutover.yml` mit beiden Rollback-Image-Variablen und dem bisherigen WanGP-Befehl ausführen; Filterpfad `ANSIBLE_FILTER_PLUGINS=/home/daniel/code/pi/filter_plugins` setzen. WanGP-Ansible-Pin bei dauerhaftem Rollback ebenfalls auf alten Commit zurücksetzen. Keine Restore-/Rollback-Ausführung war notwendig.
