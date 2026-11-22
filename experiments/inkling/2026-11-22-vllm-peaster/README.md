# Inkling 2 Mini mit vLLM auf zwei RTX 3090

[Peaster-Build 5246ccd](https://github.com/peaster/inkling-2-mini-vllm-2x3090/tree/5246ccd7b38ba500c668039c992f0e01b1976d34) mit [Originalgewichten b85c3cf](https://huggingface.co/thinkingmachines/Inkling-2-Mini/tree/b85c3cfa615fc413cc9af3379f491b963f3b586a). Modell und DSpark per SHA-256 gegen die veröffentlichten LFS-Digests geprüft. Image auf AI Lab unter `local/peaster-inkling:5246ccd`, Assets und vollständige Logs unter `/data/peaster-inkling-5246ccd`. Der erste Start scheiterte an den Schreibrechten des Testcache. Für den erfolgreichen Lauf gehörte dieser Cache der im Image verwendeten UID 0.

Text, TP2 über PCIe, NCCL P2P und Custom All-Reduce aus, spekulatives Decoding mit 7 DSpark-Drafttokens, maximal 1 Anfrage, 65.536 Kontext, 2.048 Prefill-Chunk, GPU-Memory-Utilization 0,75, Prefix-Caching aus. Die Produktion lief während der Vorbereitung. Qwen wurde für die GPU-Tests nach Leerlaufprüfung entladen. ASR, TTS und Embedding blieben geladen.

* Beide Worker meldeten je 9,32 GiB Modellbelegung. Der Engine-Log meldete 7,76 GiB verfügbaren KV-Speicher und einen Pool mit 72.093 Tokens.
* Beim Langkontext-Test erzeugte Inkling aus 64.980 Eingabetokens die richtige Antwort KUPFER-8743 mit 311 generierten Tokens einschließlich Reasoning. Gesamtzeit 21,40 Sekunden. Parallel liefen eine synthetische Sprachausgabe, Transkription und Text-Embedding.
* Niedrigste freie VRAM-Menge über den gesamten zweiten Lauf, sekündlich erfasst, 5.070 und 4.174 MiB. Die CSV enthält lokale Zeit, GPU, freie MiB, Watt und GPU-Auslastung.
* Drei ungecachte Raw-Completions mit jeweils 2.213 Eingabe- und 128 Ausgabetokens nutzten den Prompt des NInfer-Tests. Die Rate in rates.json ist eine clientseitige Schätzung ab dem ersten SSE-Textstück. Spekulatives Decoding kann mehrere Tokens pro Stück liefern. Die TTFT schließt den Prefill ein.
* Der Tool-Test prüfte die generierte Funktionswahl und das Argument. Kein Tool wurde ausgeführt. Die Begleitdienste wurden vor der GPU-Umschaltung und während der Langkontext-Anfrage aufgerufen. Ein WAV wurde nur im Speicher erzeugt und verarbeitet.
