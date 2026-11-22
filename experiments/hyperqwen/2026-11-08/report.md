# Qwen 27B auf 2× RTX 3090: tatsächlich ausgeführter HyperQwen-Vergleich

Abgeschlossen am 2026-11-08T22:22:48.648400+00:00. Die ursprüngliche Produktion ist wiederhergestellt; keine Migration wurde angewendet.

**Empfehlung: Für Hermes Local ist das getestete HyperQwen-Long-Profil mit LiteLLM-Chat-Brücke ein sinnvolles Migrationsziel.** Alle 18 nativen Aufgaben bestanden wie bei der Baseline; die Median-Laufzeiten waren in allen sechs Aufgabe/Thinking-Gruppen kürzer. Das direkte Fast-Profil ist wegen Responses-Streaming-Fehlern und seines 64K-Limits kein geeigneter Ersatz. Eine spätere Migration müsste genau das getestete Long-Profil samt API-Brücke übernehmen und die Änderung des quantisierten Checkpoints bewusst akzeptieren. Die aktuellen Produktionsdefaults bleiben unverändert.

Der Vorteil liegt hauptsächlich bei Decode und bei echten Assistentenläufen. Kalte Prefill-TTFT verbessert sich kaum; der warme Ersttoken kann im Long-Profil langsamer sein. Dies ist ein **Stack-gegen-Stack-Vergleich**, kein isolierter Runtime-A/B und kein Nachweis allgemeiner Qualitätsgleichheit.

## Relevante Nutzung und Versuchsgrenzen

Nur Metadaten der letzten 14 Tage: 60 Requests für `home-hermes`/Team `hermes-ailab`, Median 21,873 Input-Tokens, p95 29673, Maximum 31,680; alle ≤32K. Das sind Requests, keine 60 unabhängigen Gespräche. Hermes-Historie zeigte lokale Terminal-/Tool-Nutzung und keine Bildanfragen. Persönliche Inhalte wurden nicht in den Korpus oder Bericht übernommen.

Gemeinsamer privater synthetischer Korpus: 4K/16K/32K als Hauptmatrix, C1 primär und C3 sekundär bei 16K/32K; je drei gemessene Wiederholungen, verworfener Warmup. 64K C1 dreimal, 128K/240K C1 je einmal pro Thinking-Modus als Kapazitätsstichprobe. Cold = eindeutiger Präfix, reuse = identischer Request, multiturn = kontrollierter synthetischer Folge-Request. Echte generierte Tool-Historien werden zusätzlich in der nativen Suite getestet.

Produktives Sampling: Thinking low Temperatur 1/top_p .95, NoThink .7/.8; presence_penalty 1.5, top_k 20, feste Seeds. Die gesonderte greedy-Matrix verwendet Temperatur 0/top_p 1/presence 0 in beiden Armen. Outputreserve: 256 Tokens pro Mikro-Request, 2.048 pro nativem Modellaufruf. Die meisten Mikro-Ausgaben erreichen das Limit, besonders Thinking; sie sind Durchsatzproben und kein Test abgeschlossener Antworten. Reasoning- und sonstige Tokenzahlen stehen getrennt in JSON/CSV. Bei nativen Läufen enthält der Nicht-Reasoning-Anteil auch Tool-JSON.

TTFT ist Client-Walltime bis zum ersten Content- oder Reasoning-Delta. Prefill/Decode verwenden vLLM-Request-Zähler und Zeit-Histogramme; Prefill zieht Prefix-Hits ab. Das sind Engine-Request-Metriken, keine reinen Kernelzeiten. C3 dividiert durch aufsummierte Requestzeiten und ist kein aggregierter GPU-Durchsatz. Effektive Stream-TPOT steht separat in der CSV; spekulative SSE-Chunks können mehrere Tokens enthalten.

## 16K mit produktivem Sampling

Je drei Wiederholungen. TTFT und Gesamtdauer in Sekunden; eckige Klammern = Minimum–Maximum. Decode in Tok/s. „Warm“ wiederverwendet den Präfix.

| Profil | Thinking | C | Cold TTFT | Warm TTFT | Warm Gesamtdauer | Cold Engine-Prefill | Warm Engine-Decode |
|---|---|---:|---|---|---:|---:|---:|
| Baseline | aus | 1 | 8.17 [8.01–8.31] | 0.42 [0.41–0.43] | 4.74 | 2012.85 | 59.32 |
| Baseline | aus | 3 | 24.06 [11.01–24.28] | 1.19 [0.41–1.20] | 6.26 | 948.16 | 48.11 |
| Baseline | low | 1 | 8.04 [7.99–8.18] | 0.42 [0.42–0.42] | 4.72 | 2049.20 | 59.40 |
| Baseline | low | 3 | 24.16 [10.95–24.47] | 1.24 [0.43–1.28] | 6.40 | 939.96 | 47.44 |
| HyperQwen Fast | aus | 1 | 8.28 [7.93–8.42] | 0.42 [0.41–0.42] | 2.64 | 1986.13 | 114.57 |
| HyperQwen Fast | aus | 3 | 17.15 [8.76–25.41] | 1.21 [0.41–1.25] | 4.31 | 1651.07 | 76.32 |
| HyperQwen Fast | low | 1 | 8.06 [7.97–8.30] | 0.41 [0.41–0.41] | 1.99 | 2041.93 | 161.90 |
| HyperQwen Fast | low | 3 | 16.57 [8.55–25.21] | 1.21 [0.41–1.24] | 3.55 | 1709.26 | 99.27 |
| HyperQwen Long | aus | 1 | 7.94 [7.94–7.98] | 0.91 [0.90–0.91] | 2.97 | 2070.37 | 123.89 |
| HyperQwen Long | aus | 3 | 16.02 [8.32–24.80] | 1.86 [0.91–2.80] | 5.54 | 1775.32 | 69.94 |
| HyperQwen Long | low | 1 | 8.09 [8.02–8.22] | 0.51 [0.50–0.51] | 2.16 | 2035.08 | 153.22 |
| HyperQwen Long | low | 3 | 16.93 [8.37–25.14] | 1.44 [0.50–1.49] | 3.58 | 1716.25 | 103.63 |

Mikro-Erfolg mit produktivem Sampling: Baseline 161/162, Fast 161/162, Long-16K 72/72 sichtbare Ausgaben. Je ein NoThink-C3-Request von Baseline/Fast endete mit 26 gezählten Tokens, aber ohne Content-/Reasoning-Delta; als Fehler erhalten. Die frühen greedy-Baseline-Proben hatten vier weitere solche Fälle. Keine dieser Zahlen ist ein Native-Task-Pass.

## Kontext und tatsächliche Tokenlängen

Werte unten: NoThink, C1, kalter Präfix. 4–32K produktives Sampling, ≥64K gesondertes greedy-Sampling. 240K nutzt die bereinigte Baseline-Nachmessung. Alle Größen passen mit der ausgewiesenen 256-Token-Ausgabereserve. Thinking-/Warm-/Multiturn-Werte und vollständige Streuung stehen in [tables.md](tables.md).

| Ziel | Kandidat | Wiederholungen je Arm | Tatsächliche Input-Tokens | Baseline TTFT | Kandidat TTFT | Baseline/Kandidat Engine-Prefill Tok/s |
|---:|---|---:|---:|---|---|---:|
| 4,096 | Fast | 3 | 4,108 | 1.87 [1.86–1.95] | 1.88 [1.87–1.89] | 2205.77/2199.32 |
| 16,384 | Fast | 3 | 16,397 | 8.17 [8.01–8.31] | 8.28 [7.93–8.42] | 2012.85/1986.13 |
| 32,768 | Fast | 3 | 32,781 | 17.44 [17.32–17.52] | 17.05 [17.05–17.25] | 1884.53/1926.92 |
| 65,536 | Long | 3 | 65,548 | 39.62 [39.48–40.21] | 39.51 [38.83–39.62] | 1657.89/1661.91 |
| 131,072 | Long | 1 | 131,085 | 101.63 [101.63–101.63] | 100.46 [100.46–100.46] | 1291.95/1306.75 |
| 245,760 | Long | 1 | 245,773 | 249.75 [249.75–249.75] | 260.64 [260.64–260.64] | 985.28/944.14 |

Exakt 262.144 wurde ausdrücklich gestartet und vom Kandidaten vor der GPU-Initialisierung abgelehnt: Zielkontext plus acht Lookahead-Tokens überschreitet die Drafter-Kapazität 262.144. Das Long-Profil wurde deshalb separat mit **262.136** getestet; KV-Pool 312.859 Tokens. Die erfolgreiche Zwischen-Wiederherstellung nach diesem Fehler ist dokumentiert. Kein OOM und kein RoPE-/Treiber-Tuning wurde als Lösung versteckt.

Drei alte 240K-Baseline-Zellen enthielten fremde Requests in den globalen Metriken, eine war bereits vor Start busy. Ihre Engine-Raten sind unterdrückt und die Originaldaten bleiben erhalten. Die sechs 240K-Zellen wurden nach Wiederherstellung separat wiederholt. Hauptmatrix und Kandidatenmatrix waren zählerseitig frei von solchem Fremdverkehr. Frühere greedy-Baseline-Läufe überlappten teilweise mit CPU-Staging; große Kontextstufen sind ausdrücklich explorativ.

## Echte Hermes-Local-Aufgaben

Bestehendes Hermes-Image, Version 0.23.0, Commit `2bd378ed1b8d6bf2192cb26e0a55ff3091e6bd19`; sechs zentrale Code-Dateien bytegleich zur laufenden Local-Instanz. Native `AIAgent`-Ausführung mit 19 originalen Tooldefinitionen und normalem HTTPS-LiteLLM-Responses-Frontend. Separate Sessions, State und Fixture-Arbeitsverzeichnisse; keine Hauptsession oder Gateway-Neustarts. Private Alias-/Key-Zuordnung statt globaler Default-Änderungen. Long verwendet dahinter `use_chat_completions_api: true`; Fast und Baseline verwenden den direkten Responses-Backendpfad.

Je Aufgabe und Modus drei echte Läufe mit zwei Dialogrunden: Quelltext lesen/lokalisieren/erklären; `calc.py` korrigieren und echte unittest-Läufe; 1.801-zeiligen Ledger lesen, zitieren und Retention-Differenz berechnen. Folgefragen verwenden die tatsächlich erzeugten Nachrichten und Tool-Ergebnisse. Keine aufgezeichneten JSON-Replays. Zeit summiert die beiden `run_conversation`-Phasen einschließlich Hermes, Proxy, Retries und Tools; Fixture-Aufbau, Konstruktor und nachträgliches Grading sind ausgeschlossen.

| Aufgabe | Thinking | Baseline bestanden | Long+Brücke bestanden | Baseline Sekunden [Min–Max] | Long Sekunden [Min–Max] |
|---|---|---:|---:|---|---|
| Quelltext | aus | 3/3 | 3/3 | 36.46 [26.97–39.44] | 27.13 [20.57–68.28] |
| Quelltext | low | 3/3 | 3/3 | 163.92 [49.32–169.18] | 55.08 [35.11–63.74] |
| Editieren+Tests | aus | 3/3 | 3/3 | 17.15 [16.23–17.19] | 9.93 [9.65–10.33] |
| Editieren+Tests | low | 3/3 | 3/3 | 39.52 [36.11–55.83] | 16.38 [15.50–19.41] |
| Ledger+Zitate | aus | 3/3 | 3/3 | 38.99 [13.90–41.04] | 9.17 [8.87–34.83] |
| Ledger+Zitate | low | 3/3 | 3/3 | 60.07 [19.08–60.14] | 41.08 [11.24–42.62] |

**Qualität:** Baseline 18/18, Long+Brücke 18/18 nach unabhängigen Zusatzprüfungen. Alle geschützten Quell-/Test-/Ledger-Dateien blieben bytegleich. Alle 18 Editier-Artefakte über die drei Arme bestanden zusätzliche isolierte CPU-Tests für HALF_UP und beide Range-Grenzen. Keine ungültigen Tool-Argumente in diesen Suiten. Die geforderten Modell-/TP-/Batch-/Cache-Fakten und die exakte Ledger-Zeile mit Zeilennummer/Arithmetik wurden geprüft. Dies prüft die vorgegebenen Aufgaben, nicht jede freie Aussage: Eine manuelle Stichprobe fand beispielsweise eine um eine Zeile versetzte `exec`-Zitatstelle in einer Baseline-Antwort. Unterschiede in Antwortlänge, Reasoning-Tokens und Tool-Wahl erklären einen Teil des Zeitgewinns; Quantisierungsqualität lässt sich daraus nicht isolieren.

**Fast direkt:** 8/12 bestanden (Quelle 2/6, Editieren 6/6). Ein Quelllauf endete mit Kontextüberlauf, ein weiterer hatte einen unvollständigen Folge-Turn; Thinking-Quellläufe zeigten Responses-Tool-Streaming-Abbrüche (`ResponseFunctionToolCallItem.name=None`, danach unvollständiger SSE/Loop-Abbruch). Retrieval wurde in diesem 64K-Profil nicht ausgeführt, weil die Baseline dort bereits bis 71.059 Input-Tokens brauchte. Diese Fehler werden nicht durch den erfolgreichen Long/Chat-Brücken-Versuch ersetzt. Ursache kann in der getesteten vLLM-/HyperQwen-/Responses-Integration liegen; kein allgemeiner Fehlernachweis für andere Images.

**Native Begrenzungen:** Kontextprofil 131.072 wie Local, aber zehn Modell-Iterationen/Turn und 600-s-Budget, ohne persönliche SOUL/Memories, Kompression oder Hintergrundreviews. Nur lokale Datei-/Terminal-Tools und todo erlaubt; externe/persistente Tools vor Dispatch blockiert, kein MCP-Zugriff. Drei `execute_code`-Versuche wurden tatsächlich blockiert (Baseline zwei, Long einer); die Modelle arbeiteten mit erlaubten Tools weiter. Reale Tool-Verläufe divergieren; die identischen Anfangseingaben sind über Hashes belegt. Frische Sessions löschen den GPU-Präfixcache nicht: beide vollständigen Suiten hatten dieselbe Aufgabenreihenfolge, verworfenen Warmup und aktiven Präfixcache. Die beobachtete maximale native Requestgröße lag bei Long bei 73.239 Tokens.

## Exakte Stacks und relevante Startparameter

Gemeinsam: GPUs 0+1, RTX 3090 je 24.576 MiB/250 W, TP2/PP1, PHB ohne NVLink; P2P read/write CNS. Driver 590.48.01, `NCCL_P2P_DISABLE=1`, `NCCL_CUMEM_ENABLE=0`, custom all-reduce aus. GPU2 RTX 5060 Ti bleibt ausgeschlossen. Kein Treiber-, P2P-, Firmware- oder Powerlimit-Eingriff.

| Parameter | Produktion | HyperQwen Fast | HyperQwen Long |
|---|---|---|---|
| vLLM / Torch | 0.32.0 / 2.13.0+cu130 | gleich + HyperQwen-Patches | gleich + HyperQwen-Patches |
| Spekulation | aus | DFlash2, 7 Draft-Tokens | DFlash2, 7 Draft-Tokens |
| Compute / recurrent SSM | BF16 / FP32 | BF16 / FP16 | BF16 / FP16 |
| KV | fp8_e4m3 | BF16, 5 GiB/GPU | int8_per_token_head, 5,5 GiB/GPU, PTH_FA=1 |
| max-model-len / KV-Pool | 262144 / 387189 | 65536 / 129651 | 262136 / 312859 |
| util / seqs / batched tokens | .755 / 3 / 8192 | .755 / 3 / 2048 | .755 / 3 / 2048 |
| long-prefill threshold | 4096 | kein explizites Flag | kein explizites Flag |
| Prefix / chunked prefill | an / an | an / an | an / an |
| Vision | konfiguriert | an, echter Red-Image-Smoke bestanden | an, kein eigener Bild-Smoke |

Baseline: `Frozenlock/Qwen3.8-27B-int4-AutoRound` @ `b4c61732c4f2d8af323d75ba5702b5c7f3361539` (Launch verlangte `main`, lokaler Ref unverändert). AutoRound INT4 sym/group128, W4A8-Patch. Image `vllm/vllm-openai:v0.32.0`, ID `sha256:bd8a5d7a8774800c92d714c0c226b32c1863f929150f36efd610aebcd12a335d`, Registry-Digest `sha256:befccf0e7e4089aa23926bb6f887a85c0d46c2a99e6de5c5ffdf5cb7957c5b34`. Club-3090-Patches @ `87ce4b3dd4aa1ef772f5882ea87b95c9183f0450`; W4A8 aktiv, Mamba/GDN-MTP-Patches angewendet, ohne Spekulation inert. Die bestehende Produktion war somit nicht bereits HyperQwen.

Kandidat: [HyperQwen, getesteter Quellstand](https://github.com/syv-ai/HyperQwen/tree/6ab9bd05cb84b538a6595d634f3e337ac8a80856), Commit `6ab9bd05cb84b538a6595d634f3e337ac8a80856`. Lokal gebautes Image `local/hyperqwen-bench-full:6ab9bd0`, ID `sha256:e0062715fd48ecee73c9155d9e9c0c5eabce0e257d4dce287b0f22de6023b76d`. Der offizielle GHCR-Pull blieb hängen und wurde nur für diesen eigenen Pull beendet; deshalb kein Messanspruch für dessen fertiges Image. Vollständige Upstream-Patchserie, PTH und gepinntes XGrammar; kein Inference-Code-Tuning. Ein CPU-Gate wurde ausschließlich für Ubuntus `dist-packages`-Pfad erweitert. FA2/LSA nicht gebaut oder ausgewählt, KVarN installiert, aber nicht für Messungen ausgewählt.

Vorbereiteter Modell-Stack:

- Base `dbirks/Qwen3.8-27B-W4A16-AutoRound` @ `1f05c441c4e64ae0549de44fa9ea5a6d43610314`.
- Fast-Head/MTP `syvai/qwen3.8-27b-3090-fast-variant` @ `124c14e7e8c7d2f5402933b9af368e772a9fcf0c`.
- Drafter `syvai/Qwen3.8-27B-DFlash2-W4A16` @ `4d30ec736ffc6b8688dc2ae2b502d9b48bdec279`.
- PTH `b0d4f7ee228448ecc3d85a2015db208ed8d21954`; XGrammar `fa893f0cc2d117e51218e55ea5b0d88579741bf7` / Version `0.2.9.dev25+gfa893f0cc`.

Canonical CPU-Preparation mit gepinnten Cache-Refs und `HF_HUB_OFFLINE=1`; compressed-tensors INT4/group128 Body, INT8-Aktivierungen über `INT8_ACT=int8`, Fast-lm_head/MTP GPTQ-INT4 mit W4A16-Ausführung, INT8-Embedding. Der unveränderte Frozenlock-Checkpoint fiel durch Upstreams Head-/Embedding-Preparation-Prüfung und wurde nicht unter HyperQwen auf GPU getestet. Tokenizer-Dateien sind bytegleich; die Modellgewichte/Head-/KV-/SSM-Darstellung unterscheiden sich. Vision blieb aktiviert, Kandidatenlimit ein Bild/2.048 Bildtokens, GPU-Vision statt CPU-Offload. Tools, qwen3-Reasoning-Parser und qwen3_coder-Toolparser blieben aktiv. Baseline und Fast bestanden den direkten JSON-Schema-Smoke; echte Tools/Reasoning wurden auch im Long-Profil geprüft. Baseline und Fast bestanden den Red-Image-Smoke; Local hatte im untersuchten Zeitraum keine Bildnutzung. Keine allgemeine Multimodal-Parität behauptet. 322 Aufrufe der privaten Aliase einschließlich Warmups/Retries hatten laut Proxy-Metadaten null Antwort-Cache-Treffer.

## Ressourcen, Wiederherstellung und Artefakte

GPU-Memory/Power/Temperatur wurden alle zwei Sekunden für alle drei Karten aufgezeichnet. Maximale Gesamtbelegung pro 3090 in den Hauptproben: Baseline 21.937 MiB, Fast 19.043 MiB, Long etwa 19.041 MiB; Nachbardienste darin enthalten. Temperaturspitzen bis 93 °C; keine kontrollierte Takt-/Thermik-Normalisierung, kein Energieeffizienzanspruch. Die bestehende 250-W-Grenze blieb unverändert, momentane Leistungsablesungen können leicht darüber liegen. GPU2 blieb bei 671 MiB. Die Long-KV-Erhöhung um 0,5 GiB ließ mehr physischen Reservespielraum als die Baseline. Nach Abschluss waren rund 22,3 GiB RAM und 152,6 GiB Datenträger frei (`lifecycle-completion.json`).

Abschlussprüfung: Image, Argumente, Environment und GPU-Requests stimmen mit privatem Snapshot überein; LlamaSwap-Konfiguration bytegleich; HF-Ref unverändert; 21 Nachbarcontainer mit identischer ID/Image/Startzeit/RestartCount. Qwen/ASR/TTS Health 200, echtes Embedding mit 1.024 Dimensionen. Frischer normaler `home-hermes`-Responses-Aufruf erfolgreich; Prompt-Zähler der restaurierten Engine stieg um 44. Der automatisch bemessene Produktions-KV-Pool wurde beim Neustart mit 381.163 statt initial 387.189 Tokens angelegt (6,07 GiB; `restored-kv-evidence.json`). Image/Argumente und max-model-len 262.144 sind identisch; die 240K-Nachmessung bestand mit diesem restaurierten Pool. Kein dauerhaftes KV-Flag wurde angepasst. Kandidat, Benchmark-Agent-Container und private Routen/Key entfernt; zusätzlich bestätigen Datenbankzählungen null Modelle und null Schlüssel dieses Benchmarks. Restore-Watchdog und temporärer Proxy-Helfer sind beendet/entfernt. Keine Hermes-Gateway- oder fremden Service-Neustarts, keine globale Modell-Default-Änderung, kein Commit/Push.

Inaktive Kandidaten-Images und gepinnte Gewichte bleiben isoliert im privaten Benchmark-Verzeichnis für Reproduzierbarkeit. Sie sind nicht als Produktionsdienst eingerichtet. Private Restore-Inspects und Backups mit möglichen Secrets bleiben ausschließlich dort und sind nicht Teil dieser Report-Kopie.

Absoluter Artefaktpfad: `/home/daniel/code/pi/experiments/hyperqwen/2026-11-08`. Host-Daten/Restore: `/home/daniel/benchmarks/hyperqwen-20261108` auf `ailab-ubuntu`. Minimaler Reproduktionsablauf und exakte Build-/Benchmark-Befehle: [README.md](README.md). Tatsächliche Docker-Argumente: `production-summary.json`, `candidate-fast-launch.json`, `candidate-long-launch.json`; expandierter Kandidatenstart und Fehler: `candidate-*-runtime.log`.

Rohdaten: `*-raw.jsonl` (Engine-Proben), `agent/*-agent-raw.jsonl` (vollständige synthetische native Läufe), `agent/artifacts/` (tatsächliche Dateien und Tests), `corpus-*.json` plus Hashmanifest. Zusammenfassungen: `matrix-summary.csv`, `matrix-summary.json`, `agent-summary.json`, `quality-summary.json`, `comparability.json`, `failures.json`, `proxy-metadata.jsonl`, `final-verification.json`, `normal-route-verification.json`. Vergleichsgrafik: [comparison.html](comparison.html). Checks: `python3 test_harness.py`, `quality_checks.py --execute`, `comparability.py`; vollständige Dateihashes in `artifact-manifest.json`.

Beschränkungen: drei Wiederholungen der Hauptzellen, 128K/240K nur je eine; keine Langzeitstabilitäts-, universelle Qualitäts-, Multiimage- oder reine Kernel-/Runtime-A/B-Aussage.
