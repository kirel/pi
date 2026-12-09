# Qwen4-35B-A3B UD-Q6_K mit RustingStrata auf zwei RTX 3090

## 1. Umfang

Entscheidungsbenchmark für die simulierte deutsche Home-Assistant-Steuerung und disposable Hermes-Agenten. Die bestehenden Aliase home-hermes und home-ha zeigen auf Inkling. Referenzen sind die gespeicherten Läufe vom 4. Dezember mit llama.cpp Q6 High und Inkling Medium. Die 2.048-Token-Läufe und die synthetischen 512-Token-Tests werden separat verglichen.

## 2. Stacks und Protokoll

RustingStrata 1.6.1, veröffentlichtes Linux-Binary per SHA-256 abgeglichen. Der isolierte CUDA-Prozess verwendete die vorhandenen beiden Unsloth UD-Q6_K-Shards. 131.072 Kontexttokens, Q8-KV, ein Slot, MTP aus. Der frühere llama.cpp-Lauf verwendete MTP mit Tiefe zwei. Daher ist dies ein Vergleich der tatsächlich getesteten Serving-Profile. GPU0 und GPU1 erhielten je 20 Layer und alle 5.120 Experten ihrer Hälfte. Embeddings und ASR liefen auf GPU0, TTS auf GPU1. Der Worker konnte ausschließlich diese beiden GPU-UUIDs sehen.

Qwen High, Temperatur 1, top_p 0,95 und top_k 20 für die Qualität. Beide verwendeten Qwen-Templates unterstützen High. Die Inkling-Referenz verwendet natives Medium. Fixtures, HA-Auswertung und Hermes-Aufgaben haben dieselben SHA-256-Werte wie in der Q6-Referenz. HA-Seed 20261123, sechs Hermes-Replikate pro Aufgabentyp mit Seeds 20261123–20261128. Budget 32.768 je Aufruf, zehn Iterationen und 360 Sekunden je Hermes-Turn. Der lokale Orchestrator wurde für das Loopback-Netz des temporären LiteLLM-Proxys und den direkten isolierten Speed-Endpunkt angepasst. Der produktive Gateway bediente keine Benchmark-Aufgaben. Elf anfängliche HA-Fälle mit Engine-Default top_k=0 sind ausgeschlossen.

## 3. Serving und Kontext

Erster kurzer Tool-Smoke bestanden. Der 64K-High-Smoke fand das Kennwort mit 64.012 Prompttokens und ohne Cachetreffer in 19,17 Sekunden. Die Vergleichszeit für llama.cpp Q6 beträgt 20,48 Sekunden. Je Profil ein Lauf. Separates synthetisches Protokoll mit drei Wiederholungen und 512 Ausgabetokens:

| Metrik | RustingStrata Q6 Low | RustingStrata Q6 NoThink |
|---|---:|---:|
| 4K kalt, erster Token (s) | 1,52 | 1,53 |
| 16K kalt, erster Token (s) | 4,22 | 4,23 |
| 64K kalt, erster Token (s) | 19,06 | 19,04 |
| 16K warm, erster Token (s) | 0,05 | 0,06 |
| 4K/512, SSE-Decode (Token/s) | 120,57 | 120,62 |

low: Engine-Decode 120,57 Token/s, n=3.

none: Engine-Decode 120,62 Token/s, n=3.

needle_concurrent: Kennwort gefunden, 18,72 Sekunden. Paralleltest: zeitliche Überlappung True, WAV 117084 Bytes, ASR-Antwort True, Embedding 1024 Dimensionen.

needle_120k: Kennwort gefunden, 40,99 Sekunden.

Bei Low bestand die 512-Token-Ausgabe in zwei von drei Decode-Wiederholungen ausschließlich aus Reasoning. Der Durchsatz zählt alle generierten Tokens.

## 4. HA und Hermes

| Ergebnis | RustingStrata Q6 High | llama.cpp Q6 High | Inkling Medium |
|---|---:|---:|---:|
| HA Gesamtrubrik | 50/52 | 49/52 | 51/52 |
| HA strikte Aktionen | 49/52 | 49/52 | 48/52 |
| Fälle mit unerwünschten Aktionen | 1 | 2 | 0 |
| HA Ende-zu-Ende, Median (s) | 1,60 | 5,37 | 1,41 |
| Hermes, bestanden | 18/18 | 18/18 | 18/18 |
| Recherche, Median (s) | 31,79 | 23,56 | 16,03 |
| Editieren, Median (s) | 13,13 | 8,11 | 3,59 |
| Retrieval, Median (s) | 11,25 | 6,25 | 2,95 |

state-0 deutete einen gültigen Nullwert als Sensordefekt. Bei clarify-1 versuchte das Modell vor der nötigen Rückfrage eine Aktion. Der Simulator blockierte sie. Zwei Schemafehler wurden im Verlauf korrigiert. Alle 114 HA-Modellantworten endeten regulär, maximal 244 Ausgabetokens. 36/36 gewertete Hermes-Turns beendet, keine Schema-, Zeit- oder Iterationsabbrüche. 108 gewertete HTTP-200-Antworten plus sechs im Warmup. Im isolierten Engine-Log endeten alle 114 Agentenaufrufe mit stop oder tool_calls.

## 5. Ressourcen und Grenzen

Minimal freier VRAM je 3090 [6742, 4216] MiB, höchste gemessene GPU-Temperatur [91, 93] °C. Beide Karten meldeten zeitweise softwareseitige thermische Taktdrosselung. Kleinster verfügbarer Host-RAM 23,89 GiB. Messintervalle etwa zwei Sekunden. Telemetrie während des LLM-Laufs und Abschlussstatus liegen bei.

52 feste HA-Fälle, ein Seed, kein statistischer Beleg für einen allgemeinen Qualitätsgewinn von einem Fall. Der historische 3-Client-Raw-Completions-Burst und Vision wurden für dieses Text-/Tool-Profil nicht gemessen. Die frühere 2.048-Token-HA-Serie und der Speedvergleich mit Qwen UD-IQ4_XS verwenden andere Profile. Die vollständigen Fixture-Antworten verbleiben auf AI Lab unter /data/rustingstrata-q6-20261206/qwen4-rustingstrata, die teilbaren Rohdaten enthalten Metriken und Fall-IDs.

## 6. Wiederherstellung und Entscheidung

Inkling wieder geladen, home-hermes bestätigte RESTORE_OK. TTS erzeugte Audio, ASR lieferte eine Transkription und das Embedding hatte 1.024 Dimensionen. Die produktiven Aliase blieben auf Inkling. Für HA ist RustingStrata das schnellere der beiden gemessenen Q6-Profile. Inkling erreicht die beste HA-Gesamtrubrik und die kürzesten Medianzeiten in allen drei Hermes-Aufgabentypen. Die vorhandenen Gewichte wurden wiederverwendet. Das Arbeitsverzeichnis des Versuchs auf AI Lab belegt 30 MiB einschließlich Binary und Protokollen.
