# Qwen4 W4A16 mit vLLM TP2 über PCIe

## 1. Ergebnis

HA 42/52 bei 1,087 s Median, Hermes 18/18. Referenz Inkling Medium 51/52 und 18/18. Der Ablauf mit CUDA Graphs und die thermisch begrenzte Eager-Messung sind in den [Vergleichscharts](vergleich.html) separat ausgewiesen.

## 2. Stacks und Messbedingungen

Tech2wild W4A16-FP8PLE mit INT4-Experten, BF16-Dense und FP8-N-Gramm-Tabelle auf NVMe. Modellrevision ee8dacf40c7a45f43a4ede1843499e99cbfb09b1, 57 Dateien und 45.756.187.148 geprüfte Bytes. Der offizielle HF-Downloader benötigte 33:29 Minuten. vLLM 0.1.dev26393+gf247de72b, Bild sha256:35f69816aef3217582356dad224c86c4bacd4fe301ef9c53b97e2b656d0321f8. Zwei RTX 3090 über PCIe, NCCL P2P deaktiviert, ein Slot, Kontext 131.072, MTP=1, KV-Dtype auto mit BF16-Modell, Prefix-Caching aktiv, VRAM-Budget 0,74. Die beiden Worker meldeten je 12,33 GiB für das Modell. Graph-Capture belegte je 0,17 GiB. KV-Pool laut Engine 220.352 Tokens. GPU2 blieb ausgeschlossen.

[Modellkarte und Rezept](https://huggingface.co/Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE/tree/ee8dacf40c7a45f43a4ede1843499e99cbfb09b1)

## 3. Geschwindigkeit und Kontext

Median gültiger Läufe. Der Client misst TTFT inklusive Reasoning, Streaming-Decode zählt alle Ausgabetokens. Eager lieferte zwölf kalte Messungen, anschließend griff der Temperaturschutz. Im Graph-Profil wartete das Skript zwischen synthetischen Hauptthread-Anfragen auf maximal 80 °C pro GPU. Die Wartezeit liegt außerhalb der Einzelmessung. Historische Engine- und Quant-Konfigurationen siehe [QEngine-Vergleich](../../qengine-qwen4/2026-12-06/REPORT.md).

| Stufe | n | TTFT s | Sichtbar s | Client tok/s | Engine tok/s |
|---|---:|---:|---:|---:|---:|
| cold-4096-low | 3 | 0,756 | 0,908 | 162,38 | 168,57 |
| cold-4096-none | 3 | 0,775 | 0,775 | 71,07 | 106,18 |
| cold-16384-low | 3 | 3,176 | 3,409 | 165,63 | 169,21 |
| cold-16384-none | 3 | 3,155 | 3,155 | 91,42 | 136,17 |
| cold-65536-low | 3 | 12,925 | 13,078 | 152,67 | 158,63 |
| cold-65536-none | 3 | 12,881 | 12,881 | 79,89 | 119,45 |
| decode-4096-low | 3 | 0,825 | – | 161,57 | 161,88 |
| decode-4096-none | 3 | 0,824 | 0,824 | 155,91 | 156,21 |
| warm-16384-low | 3 | 0,104 | 0,244 | 171,3 | 178,04 |
| warm-16384-none | 3 | 0,084 | 0,084 | 179,32 | 267,02 |

## 4. Qualität und Agenten

HA-Seed 20261123, Qwen High, Temperatur 1, top_p 0,95, top_k 20, 32.768 Ausgabetokens je Aufruf. 44/52 bestanden den strikten Aktionstest. 3 Fälle mit unangeforderter Aktion, 2 Schemafehler. 0 Tokenlimit-Treffer bei 125 Backend-Antworten. Ohne regulären Abschluss: clarify-0. Rubrikfehler: compound-7, state-0, state-3, state-5, clarify-0, clarify-1, clarify-2, voice-stop, followup-correction, failure-1. Bei clarify-2 wurde die unzutreffende Behauptung über fehlenden Zugriff trotz Rückfrage als Textfehler gewertet.

Hermes: 36/36 abgeschlossene Turns. 98 HTTP-Aufrufe, 0 bestätigte Ausgabelimits, 98 ohne verwertbares Limit-Signal. Iterations- und Zeitbudget zehn beziehungsweise 360 Sekunden je Turn. Median je Aufgabentyp: source_high 18,399 s, edit_high 9,866 s, retrieval_high 6,995 s.

## 5. Ressourcen und Voice

Minimum freier VRAM GPU0/GPU1: [4108, 3150] MiB. Temperaturmaximum: [90, 93] °C. Eager: [4098, 3142] MiB, [90, 93] °C. Alle fünf Gateway-Smokes im Eager- und Graph-Profil bestanden. Die Dauer unter Last beeinflusst die thermische Reserve.

Kontext- und Voice-Messungen: [{"kind": "needle_concurrent", "found": true, "seconds": 13.3697, "companions": {"tts_s": 3.907, "tts_bytes": 117084, "asr_s": 0.287, "embed_s": 0.081, "embed_dim": 1024, "overlapped_with_llm": true, "asr_ok": true}}, {"kind": "needle_120k", "found": true, "seconds": 24.025, "companions": null}].

## 6. Wiederherstellung und Platz

Funktionale Rückprüfung: {'home_hermes': True, 'asr': True, 'tts': True, 'embedding': 1024, 'running': ['Inkling-2-Mini-vLLM', 'qwen3-embedding', 'qwen3-tts', 'whisper-large-v3-turbo-q8-crispasr']}. Der erste Start wurde durch eine Statusabfrage am alten Inkling-Upstream unterbrochen und vor jeder Wertung ausgeschlossen. Nach Eager und Graph wurden Baseline und Sprachdienste erneut geprüft. Bei 611 GiB freiem Speicher vor dem Download war keine Löschung alter Experimente nötig. Modell und gepinntes Image verbleiben auf dem AI Lab. Temporäre OCI-Transferdateien wurden nach erfolgreicher Hashprüfung entfernt. Historische Werte, private Geräteaktionen und Live-Aliase wurden nicht bearbeitet.
