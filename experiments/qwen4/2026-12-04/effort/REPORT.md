# Inkling-2-Mini Medium und Qwen4-35B-A3B UD-Q6_K High

## 1. Umfang

Zwei getrennte Kandidaten. Inkling unterstützt Medium nativ (0,7). Das gepinnte Qwen-Template erlaubt off, low, high und xhigh. Qwen High ist keine Entsprechung von Inkling Medium. Keine Messwerte aus dem früheren 2.048-Token-Lauf werden mit den neuen Ergebnissen gepoolt.

## 2. Stacks und Protokoll

Zwei RTX 3090, residente Embeddings, ASR und TTS. Die HA-Suite umfasst 52 simulierte Fälle mit Seed 20261123 und 32.768 Ausgabetokens je Modellaufruf. Hermes bearbeitet drei zweistufige Fixture-Aufgaben, je sechs Wiederholungen mit Seeds 20261123–20261128. Hinzu kommt ein ungewerteter Source-Warmup. Je Agententurn gelten zehn Iterationen, 360 Sekunden und 32.768 Ausgabetokens pro Modellaufruf. Der isolierte LiteLLM-Prozess verwendet das vorhandene lokale Image und den Responses/Chat-Pfad. Keine produktiven Hermes-Sitzungen oder HA-Geräte werden eingesetzt.

## 3. Kontext und Smoke

Die durchgängige Reasoning-Auflösung wird je Kandidat separat geprüft. Der Q6-Worker fand das exakte Kennwort bei 64.012 Eingabetokens in 20,48 s und erzeugte den angeforderten strukturierten Toolcall. /apply-template lieferte für high explizit „Reasoning effort is set to high“ und wies medium zurück.

## 4. Qualität und Laufzeit

Inkling Medium HA: 51/52 insgesamt, 48/52 strikt, 0 Fälle mit unerwünschten Aktionen. Median 1,405 s. Bei state-6 verwechselte die Antwort Fenster mit Rollos. Alle 134 Modellantworten lagen unter dem Ausgabelimit (Maximum 212 Tokens).

Inkling Hermes: 18/18 gewertet und ein bestandener ungewerteter Warmup. Recherche 16,026 s, Editieren 3,594 s und Retrieval 2,946 s (Mediane, je n=6). Keine Schemafehler, alle gewerteten Turns abgeschlossen. 95 HTTP-200-Antworten, deren Token-Abbruchstatus wegen Streaming unbekannt ist.

Qwen4 Q6 High HA: 49/52 insgesamt und 49/52 strikt. In zwei Fällen wurden drei unerwünschte Aufrufe blockiert (compound-7, clarify-0). Bei state-0 deutete die Antwort einen gültigen Nullwert fälschlich als Sensorfehler. Ein separater Schemafehler wurde im Verlauf korrigiert. Median 5,365 s. Keine der 113 Antworten erreichte das Tokenlimit, Maximum 290 Tokens.

| Zwei-Turn-Aufgabe | Inkling Medium, Median [Spanne] in s | Qwen4 Q6 High, Median [Spanne] in s |
| --- | ---: | ---: |
| Recherche | 16,03 [14,05–17,44] | 23,56 [21,73–24,97] |
| Editieren | 3,59 [3,51–7,40] | 8,11 [7,43–9,78] |
| Retrieval | 2,95 [2,33–3,30] | 6,25 [4,69–8,53] |

Beide Kandidaten bestanden alle 18 gewerteten Aufgaben und den Warmup. Alle 36 gewerteten Turns je Kandidat meldeten Abschluss. Keine ausgewiesenen Zeit- oder Iterationsabbrüche. Qwen4: 96 gewertete HTTP-Aufrufe, alle HTTP 200, Token-Abbruchstatus bei allen unbekannt (Streaming). Die HA-Antworten enthalten konkrete Finish-Gründe und Tokenzahlen. Die Stichproben erlauben keine isolierte Aussage über den Effekt von Quantisierung oder Reasoning-Stufe.

## 5. Ressourcen

Q6 auf GPU0+1, 131.072 Kontexttokens, Q8-K/V, ein Slot, MTP-Tiefe zwei und CPU-mmap für Engram. Die beiden SHA-256-geprüften Shards bleiben unter /data/qwen4-20261204/model/UD-Q6_K (zusammen 50.947.469.600 Bytes). Der vorhandene BF16-Projektor wurde wiederverwendet. Minimum freier VRAM 4.926 / 4.700 MiB einschließlich residentem Embedding, ASR und TTS. Host-MemAvailable mindestens 22.188 MiB. Kurzzeitige Swap-I/O-Spitze 85,65 MiB/s, keine anhaltende Überschreitung der Abbruchschwelle (fünf aufeinanderfolgende Zwei-Sekunden-Messungen über 64 MiB/s). Die RAM-Messung gilt für den gesamten Host. Die Engine lieferte keine auswertbaren Einzelgrößen der Puffer im erfassten Containerlog.

## 6. Wiederherstellung

Der Q6-Test wartet auf beide geprüften Shards und den Abschluss des Inkling-Arms. Vor dem Ausladen werden Router-In-flight-Snapshot sowie laufende und wartende vLLM-Anfragen geprüft. Ein separater systemd-Stop-Hook wiederholt bei Bedarf die Wiederherstellung. Ein erfolgreicher Abschluss erfordert einen tatsächlichen home-hermes-Aufruf und erfolgreiche Anfragen an alle drei Begleitdienste.

Wiederherstellung erfolgreich. home-hermes antwortete mit RESTORE_OK, TTS erzeugte WAV, ASR lieferte eine Transkription und das Embedding hatte 1.024 Dimensionen. Inkling und alle drei Begleitmodelle liefen wieder. Vergleich der 32 Nachbarcontainer (ID, Image, Startzeit und Neustarts) identisch: True. Die temporären Benchmarkcontainer sind beendet. Siehe qwen4-ud-q6-k-high/restore.json.
