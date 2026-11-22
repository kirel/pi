# Inkling 2 Mini mit NInfer auf den zwei RTX 3090

## Hermes mit echten Werkzeugen

| Profil | Code + Folgefrage | Nachschlagen + Folgefrage | Bestanden | GPU-Energie Code / Nachschlagen |
|---|---:|---:|---:|---:|
| NInfer Default, 1 × 3090 | 7,11 s | 13,24 s | 6/6 | 0,53 / 0,99 Wh |
| NInfer Default, 2 × 3090 | 6,82 s | 12,40 s | 5/6 | 0,75 / 1,38 Wh |
| NInfer explizites DSpark, 1 × 3090 | 8,82 s | 12,08 s | 5/6 | 0,65 / 0,90 Wh |
| NInfer explizites DSpark, 2 × 3090 | 7,51 s | 4,75 s | 5/6 | 0,84 / 0,54 Wh |
| Unsloth llama.cpp, 1 × 3090 | 15,88 s | 10,21 s | 6/6 | – |
| Qwen3.8-27B vLLM, 2 × 3090 | 17,40 s | 12,64 s | 6/6 | 2,38 / 1,74 Wh |

## Durchsatz und Speicher

| Profil | Prefill Tokens/s | Decode Tokens/s | Min. VRAM frei GPU 0 / GPU 1 | 58.007 Tokens + Antwort |
|---|---:|---:|---:|---:|
| NInfer Default, 1 × 3090 | 1899,5 | 105,7 | 1462 / 20832 MiB | 76,2 s |
| NInfer Default, 2 × 3090 | 1854,9 | 107,2 | 8058 / 13218 MiB | 78,7 s |
| NInfer explizites DSpark, 1 × 3090 | 2059,9 | 64,3 | 1448 / 20832 MiB | 76,9 s |
| NInfer explizites DSpark, 2 × 3090 | 1851,1 | 65,9 | 8042 / 13214 MiB | 79,7 s |
| Unsloth llama.cpp, 1 × 3090 | 597,8 | 55,7 | – | – |
| Qwen3.8-27B vLLM, 2 × 3090 | – | – | 6124 / 5212 MiB | – |

## Versuchsaufbau

Alle Messwerte stammen vom AI Lab am 21. November 2026. LlamaSwap wechselte die Backends über seine bestehende 3090-Gruppe. GPU 0 und GPU 1 sind RTX 3090 mit je 24 GiB. GPU 0 trug Embedding und ASR (974 und 1.342 MiB Prozessspeicher), GPU 1 TTS (3.288 MiB). Während eines Modellwechsels waren ohne Chatmodell 21.783 und 20.832 MiB frei. Die RTX 5060 Ti war für die Benchmark-Container unsichtbar.

- NInfer-all `2026-11-21.2+395ce8b`, CUDA 12.9 / SM86, Treiber 590.48.01. Verwendet wurde das konvertierte UD-IQ4_XS mit mitgeliefertem DSpark, 16.790.806.016 Bytes, SHA-256 `3701f1bf73d5f4ae3dd37e57c1a80817f2860f1c12b7d6de8815e1faf05b5a49`. Beide Release-Archive und die Modellgewichte wurden vor dem Start gegen die veröffentlichten Prüfsummen geprüft. [Modell](https://huggingface.co/WaveCut/Inkling-2-Mini-UD-IQ4_XS-NInfer-v3) · [Engine](https://github.com/iamwavecut/ninfer-all)
- Gemeinsame NInfer-Einstellungen waren `--max-context 65536 --max-concurrency 1 --kv-dtype fp16`. Für eine GPU war nur GPU 0 sichtbar. Für zwei GPUs kamen `--devices 0,1 --tensor-parallel` hinzu. Im Log standen die Expertenbereiche 0–63 und 64–127 sowie der Transfer über Host-RAM. Beim Default aktiviert das Modell DSpark selbst mit bis zu drei Entwurfstokens. Mit explizitem `--spec dspark` meldete die Engine bis zu sieben. [Inkling-Dokumentation](https://github.com/iamwavecut/ninfer-all/blob/395ce8b85627bcb2d53a1a81623088eab755443c/docs/inkling2.md)
- Als Referenzen liefen das vorhandene Unsloth llama.cpp mit demselben Basisquant, einer GPU, Flash Attention, ubatch 64 und 65.536 Tokens sowie das reguläre Qwen3.8-27B AutoRound mit vLLM und TP2. Qwens konfiguriertes Kontextfenster beträgt 262.136 Tokens. Die Endpunkte gingen direkt über LlamaSwap. [Vorheriger Vergleich einschließlich der Qwen-Konfiguration](../2026-11-20/README.md)
- Das [Hermes-Testprogramm](../2026-11-20/agent_bench.py) lief in einem temporären Container mit frischem Zustand. Zwei Aufgaben mit je einer Folgefrage und drei Seeds pro Aufgabe. Beim Code musste der Agent die Cent-Rundung reparieren und Tests ausführen. Beim Nachschlagen musste er zwei Datensätze vergleichen und die richtige Zeile zitieren. Die Wertung prüfte auch die Tool-Schemas. Die Zeit umfasst beide Antworten und alle Werkzeugaufrufe. Die Mediane berücksichtigen alle Versuche einschließlich Fehlschlägen. Prompt-Caches waren innerhalb eines Profils warm oder kalt je nach Vorgeschichte. Die Aufgaben erlauben unterschiedlich viele Modell- und Werkzeugaufrufe.
- Der Durchsatztest verwendete drei leicht verschiedene Prompts zu je 2.213 Tokens, jeweils 128 erzwungene Ausgabetokens, Greedy-Decoding und null gecachte Eingabetokens. Die Werte sind Mediane der Server-Timings. Beim langen Test lag der gesuchte Datensatz im Inneren einer synthetischen Tabelle. Unmittelbar danach musste derselbe Server in einer frischen Anfrage `17 × 23` beantworten.
- VRAM und Leistung beider Karten wurden sekündlich abgefragt. Energieangaben sind Schätzungen für die zwei Grafikkarten einschließlich residenter Dienste während der Hermes-Aufgaben. Gesamtsystemverbrauch, Last durch gleichzeitige Sprachsynthese und parallele Hermes-Nutzer wurden hier nicht gemessen.

## Einordnung

Bei automatischem DSpark lieferte die zweite Karte 1,4 % mehr Decode-Tokens/s. Der lange Prompt inklusive Antwort brauchte 2,5 s länger. Bei beiden Aufgaben war der geschätzte Energiebedarf der zwei GPUs im Single-GPU-Profil niedriger. CPU, Netzteilverluste und Lüfter sind in dieser Messung nicht erfasst.

Im Default auf GPU 0 bestanden alle sechs Hermes-Läufe. Im Default auf zwei Karten sowie in beiden Läufen mit explizitem DSpark trat jeweils ein fehlerhafter Aufruf von `terminal` auf. Der Agent übergab `code` anstelle des Pflichtfelds `command`, konnte den Fehler korrigieren und bestand die vier Unit-Tests. Das Wertungsschema zählt den ungültigen Aufruf als Fehlschlag. Drei Wiederholungen derselben zwei Aufgaben reichen für einen Vergleich dieser Arbeitsabläufe. Eine allgemeine Aussage über die Modellqualität oder einen durch Multi-GPU verursachten Qualitätsverlust lässt sich daraus nicht ableiten.

Alle vier NInfer-Profile fanden beim 58K-Test die richtige Route, Prüfsumme und Aufbewahrungsdauer. Alle beantworteten danach die kurze neue Anfrage korrekt mit 391. Bei drei weiteren kurzen Chatfragen lieferten llama.cpp und alle NInfer-Profile dieselben Antworten. Zusätzlich wurden drei identische vorab tokenisierte Prompts ohne Chat-Template eingespielt. Bei jeweils 16 greedy generierten Tokens stimmten alle NInfer-Profile miteinander überein. Gegenüber llama.cpp waren die ersten 7, 16 und 1 Tokens der jeweiligen Folge identisch. Diese kurzen Stichproben messen weder Perplexität noch die Übereinstimmung mit einem höherpräzisen Referenzmodell.

Die Ergebnisse pro Durchgang, rohe Token-IDs und Timings stehen in [summary.json](summary.json). Die Benchmarkscripte, das geprüfte Modell und die privaten Rohprotokolle liegen auf dem AI Lab unter `/data/ninfer-bench-20261121`.

## Wiederherstellung

Die aktive LlamaSwap-Konfiguration wurde bytegleich mit dem ursprünglichen Snapshot verglichen. Qwen lieferte über `/v1/chat/completions` für 8 × 7 die Antwort 56. Der Backend-Endpunkt `/v1/models` meldete 262.136 Tokens. Qwen, Embedding, ASR und TTS standen auf `ready`. Die drei Begleitdienste lieferten HTTP 200 auf ihren Health-Endpunkten. Es lief kein NInfer-Container mehr.
