# Inkling 2 Mini · Peaster v0.2.0 auf zwei RTX 3090 (2026-11-27)

## 1. Verdict & Scope

- **Entscheidung:** Peaster v0.2.0 mit drei Sequenzen, 2.048 Prefill-Tokens und 512-Token-Präfix-Checkpoints im bestehenden Inkling-Profil aktiv lassen. Der zweite Request mit gemeinsamem 16K-Präfix startet in 0,15 statt 3,91 Sekunden. Die drei warmen parallelen Requests liefern nach dem Warmup 24 % mehr Tokens pro Sekunde.
- **Umfang:** Runtime-A/B mit realem LiteLLM-Smoke, 118K-Abruf und paralleler ASR-, TTS- und Embedding-Last. Alias-Zuordnung aus [llms.yml](../../../group_vars/all/llms.yml). `home-hermes` nutzt `Inkling-2-Mini-vLLM`, `home-ha` und `home` die `-nothink`-Variante.

## 2. Tested Stacks

| Einstellung | Baseline | Kandidat |
| --- | --- | --- |
| Image | `local/peaster-inkling:5246ccd` | `local/peaster-inkling:5c28b63` |
| vLLM-Paket | `0.1.dev25855+g7cb5dae22` | identisch |
| Checkpoint | Inkling 2 Mini `b85c3cf` mit DSpark | identisch |
| GPUs | RTX 3090 GPU0+GPU1, TP2 über PCIe, kein NCCL-P2P oder Custom All-Reduce | identisch |
| Kontext / GPU-Budget | 131.072 / 0,80 | identisch |
| Sequenzen / Prefill-Chunk | 1 / 1.024 | 3 / 2.048 |
| Prefix-Caching | aktiv | aktiv, Checkpoints alle 512 Tokens |
| DSpark | 7 Draft-Tokens | 7 bei einer Sequenz, 3 ab zwei Sequenzen; reduzierte englische Draft-Vokabelliste deaktiviert |

Der Kandidat übernimmt die unveränderten SM86-Adapter und den bestehenden Basis-Digest. Für den lokalen Overlay-Build wurde der Tuning-Patch von `5246ccd` fuzz-frei rückgängig gemacht und durch den Patch von `5c28b63` ersetzt. Das Overlay benötigt rund 1,4 MB zusätzliche Image-Layer und verwendet den vorhandenen Modellmount. [Peaster v0.2.0](https://github.com/peaster/inkling-2-mini-vllm-2x3090/tree/v0.2.0)

## 3. Speed & Context Matrix

Zeit bis zum ersten Token in Sekunden, jeweils Median aus drei gültigen Wiederholungen. Der kalte 64K-Baselinewert für `none` enthält zwei gültige Läufe. Eine Zeile mit 64 Cache-Hits während des parallelen Gateway-Smokes wurde ausgeschlossen.

| Messung | Baseline `none` | Baseline `low` | Kandidat `none` | Kandidat `low` |
| --- | ---: | ---: | ---: | ---: |
| Kalt 4K | 0,935 | 0,938 | 0,938 | 0,945 |
| Kalt 16K | 3,720 | 3,730 | 3,868 | 3,886 |
| Kalt 64K | 17,380 | 18,270 | 16,483 | 16,235 |
| Warm 16K | 0,105 | 0,111 | 0,109 | 0,102 |
| 512 Ausgabetokens, SSE / Engine (tok/s) | 115,1 / 115,0 | 109,1 / 109,0 | 127,3 / 127,1 | 118,1 / 118,0 |

- **Gemeinsamer 16K-Präfix mit wechselndem Ende:** Der zweite Request hatte 0 bzw. 16.384 Cache-Hits und brauchte 3,913 bzw. 0,148 Sekunden. Der dritte Request brauchte 0,151 bzw. 0,147 Sekunden. Je ein Durchlauf pro Profil. Beim ersten Kandidatenstart lag der zweite Request ebenfalls bei rund 0,15 Sekunden.
- **Drei warme Requests mit je 128 Ausgabetokens:** 356 → 443 aggregierte tok/s, 1,079 → 0,867 Sekunden pro Burst, mediane TTFT 0,430 → 0,151 Sekunden. Drei gemessene Bursts je Profil mit synthetischen Tokenprompts aus demselben Generator. Der erste Burst war ungewertet und dauerte beim Kandidaten durch JIT 5,23 Sekunden, bei der Baseline 1,09 Sekunden.
- **Gefüllter Kontext:** Beide Profile fanden die exakte Nadel bei rund 118.000 Eingabetokens. Kandidat 36,07 Sekunden, Baseline 38,15 Sekunden. Beim 64K-Lauf mit parallelen Begleitdiensten fanden beide die Nadel. Kandidat 22,86 Sekunden, Baseline 21,55 Sekunden.

## 4. Quality & Agent Reliability

Über die produktiven LiteLLM-Routen bestanden `home-hermes` über `/v1/responses` mit dem lokalen Hermes-Key, der Tool-Roundtrip und sechs separate Vision-Requests über `home`, `home-fast`, `home-smart`, `home-ha`, `home-vision` und `home-hermes`. Die Alias-Matrix wurde mit dem Gateway-Admin-Key ausgeführt.

Die erste Testumschaltung wurde wegen Reasoning-Ausgabe auf `home-ha` zurückgerollt. Der Vergleich zeigte sowohl über `home-ha` als auch bei einer direkten Anfrage mit `reasoning_effort: none` auf beiden Builds dieselbe korrekte Antwort und dieselben 206 Reasoning-Zeichen. Das getestete `none`-Verhalten unterdrückt Reasoning bei diesem Prompt nicht vollständig. Die vollständige HA-Simulation und die Hermes-Agent-Suite waren für den Runtime-Smoke nicht Teil dieses Laufs.

## 5. Resources, Coexistence & Limits

- 230.604 KV-Tokens beim Start, entsprechend 1,76× dem konfigurierten Kontextfenster. Die 118K-Nadel qualifiziert einen langen Request.
- Minimal freier VRAM auf GPU0/GPU1 während des Kandidatenlaufs 4.424 / 3.466 MiB, Baseline 4.282 / 3.172 MiB. Temperaturspitzen 91 / 92 °C, Baseline 90 / 92 °C. GPU2 wurde dem Inferenzcontainer nicht zugewiesen.
- Während des 64K-Requests lieferten TTS in 6,035 Sekunden ein WAV, ASR in 0,299 Sekunden die erwartete deutsche Transkription und Embedding in 0,035 Sekunden einen 1.024-dimensionalen Vektor.
- Der erste Modellaufruf nach der erneuten Umschaltung dauerte einschließlich Warmup 137 Sekunden. Die LlamaSwap-Konfigurationsneuladung startete die verwalteten Begleitmodelle ebenfalls neu.

## 6. Restoration & Cleanup

Die erste Rückkehr zum alten Image stellte die Live-YAML bytegenau wieder her. Danach wurden die vier Modelle erneut geladen und die Baseline über LiteLLM geprüft. Nach dem zweiten erfolgreichen Test blieb der Kandidat aktiv. Live wurde ausschließlich der Inkling-`cmd` geändert und mit LlamaSwaps Config-Watcher geladen. Die Konfiguration und der laufende Modellbefehl wurden gegen den Repository-Eintrag abgeglichen. LlamaSwap und LiteLLM behielten ihre Containerlaufzeit, alle vier verwalteten Modelle meldeten `ready`, LiteLLM-Readiness lieferte HTTP 200.

Rollback-YAML, Buildkontext und altes Image liegen auf `ailab-ubuntu` bereit. Die Rohmessungen und die Zusammenfassung stehen in diesem Verzeichnis. Das Update verändert weder die Gewichte noch das konfigurierte Kontextlimit.
