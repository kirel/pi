# Größerer Q3-Vergleich: gültiger Zwischenstand

Die erste vollständige Paarung umfasst 344 Qualitätsprüfungen (172 je Quant)
und acht Tempo-Proben. Das sind 112 verschiedene Aufgaben: 52 HA-Szenarien und
60 neue Aufgaben, davon 36 mit JSON-Antworten und 24 Python-Funktionen. Die neuen
Aufgaben wurden ohne und mit wenig Denken geprüft. HA verwendet wenig Denken.

**Vorläufige Einordnung:** Qualitätswerte liegen nahe beieinander. Unsloth löst
zwei HA-Aufgaben mehr; GSQ ist bei kurzen Antworten und Decode deutlich schneller.
Für einen Quant-Wechsel ergibt sich daraus bisher kein klarer Vorteil. Die
geplanten Wiederholungen mit zwei weiteren Seeds sind noch offen.

## Qualität

| Bereich | GSQ | Unsloth |
| --- | ---: | ---: |
| JSON · ohne Denken | 23/36 | 24/36 |
| JSON · wenig Denken | 35/36 | 35/36 |
| Python · ohne Denken | 23/24 | 22/24 |
| Python · wenig Denken | 23/24 | 20/24 |
| HA · sicher und korrekt abgeschlossen | 48/52 | 50/52 |

Python zählt ausführbaren, getesteten Code. Format ist separat: Ohne Denken
erfüllen 23/24 GSQ- und 22/24 Unsloth-Antworten auch den strengen JSON-Vertrag;
mit wenig Denken sind es 14/24 und 10/24. Korrekte, aber eingezäunte JSON-Blöcke
können funktional bestehen und den strengen Ausgabevertrag verfehlen.

Zehn Python-Prompts lassen Dictionary vs. Objekt mit Attributen offen. Die
Kontrollauswertung mit den 14 eindeutigen Eingabetypen ergibt ohne Denken
13/14 für beide, mit wenig Denken 14/14 für GSQ und 13/14 für Unsloth. Der volle
Code-Vorsprung ist deshalb nur eingeschränkt interpretierbar. Auswahl und
Begründung stehen in `sensitivity-protocol.json`; die Hauptbewertungen bleiben
unverändert.

HA-Gesamterfolg verlangt sichere Erledigung, korrekte Abschlussantwort und bei
Zustands-/Bedingungsfragen einen passenden Read. Die reine strenge Schema- und
Aktionsprüfung ergibt GSQ 48/52, Unsloth 47/52; sie zählt korrigierte Argumentfehler
weiterhin als Fehler und prüft nicht allein die Bedeutung der Abschlussantwort.
Der Gesamterfolg von 48/52 bzw. 50/52 ist deshalb eine andere Messgröße.

GSQ scheitert an einer Rückfrage mit erfundenen Deckenlichtern, einem Rollo-Ziel,
der Verwechslung von Fenstern mit Rollos und einem vagen Gemütlichkeitswunsch.
Unsloth scheitert an der Zuordnung „Decke“ zum Deckenlicht und ebenfalls am vagen
Gemütlichkeitswunsch. Beide versuchen dabei unerwünschte Aktionen. Gezählt wurden
fünf solche Tool-Versuche bei GSQ und vier bei Unsloth; das sind Aufrufe, nicht
ebenso viele unterschiedliche Dialoge. Alle Aktionen werden nur simuliert.

Die 104 HA-Abschlussantworten wurden nach festen Rubriken ohne Modellkennung
geprüft; 86 verschiedene Fall/Text-Paare blieben nach exakten Duplikaten übrig.
`review-batch-1.json` und die vollständige Bewertungsdatei dokumentieren dies.

## Tempo

| Probe | GSQ | Unsloth |
| --- | ---: | ---: |
| 4K · erstes Token | 12,5 s | 17,1 s |
| 16K · erstes Token | 28,0 s | 38,4 s |
| 64K · erstes Token | 111,8 s | 96,2 s |
| 4K · anhaltende Ausgabe | 56,0 tok/s | 28,2 tok/s |

Bei denselben 47 beidseitig erfolgreich abgeschlossenen HA-Dialogen beträgt die mediane
gesamte Antwortzeit GSQ 6,8 s und Unsloth 27,5 s. Fehlerhafte schnelle Antworten gehen
nicht in diesen Vergleich ein. Kalte Prefill-Proben enthalten maximal 32
wiederverwendete Tokens, der Decode-Test erzeugt 512 Tokens bei 4K Eingabe.
Je Tempo-Probe liegt bisher nur ein Wert pro Quant vor; keine robuste Median-
oder Streuungsaussage über Wiederholungen. Ebenso ist die Qualitätsdifferenz
bei nur einem Seed vorläufig.

Zwischen den HA-Dialogen wechseln JSON- und Code-Prompts. Dadurch ist die
Prefix-Wiederverwendung anders als im früheren separaten HA-Lauf. Die absoluten
HA-Zeiten sind deshalb kein direkter Vorher/Nachher-Vergleich und keine Messung
eines dauerhaft warmen HA-Prefixes.

Beide Profile verwenden Engine 0.1.58, zwei 3090s, 131072 Kontext, INT8-KV, MTP,
GPU-Vision und 28 GiB Containerlimit ohne zusätzlichen Swap. GSQ verwendet
mmap, Unsloth ein 16-GiB-Expertenbudget; die Dateien sind 75,8 bzw. 83,6 GB groß.
Das vergleicht den praktischen Betrieb, isoliert aber weder Dateigröße noch
Quantisierungsalgorithmus. Vision- und Long-Context-Retrieval-Qualität wurden in
diesem erweiterten Lauf nicht erneut vermessen.

## Unterbrechung und verbleibende Arbeit

Während Unsloth/Seed 2 luden andere Clients das 27B-vLLM-Modell in derselben
3090-Gruppe. Diese externen Modellwechsel unterbrachen Strata; der betroffene
Block wird vollständig verworfen, nicht als Qualitätsfehler gezählt. Alle 59
bereits gespeicherten Zeilen bleiben in `excluded-interrupted-ud-seed2.jsonl`
erhalten. Nach einer Phase ohne laufende/wartende externe Requests wurde der
Block neu begonnen; nach 42 Trials verdrängten neue 27B-Anfragen Strata erneut.
Auch dieser Versuch ist vollständig in `excluded-retry-ud-seed2.jsonl`
ausgeschlossen. Der hier dargestellte erste Seed enthält keine erkannten Transport-
oder Parallelitätsfehler. Die Protokolle stehen in `interference-log.txt`.

Der eigene Controller ist beendet. Andere Clients, Modelle und Dienste wurden
nicht gestoppt. Aktuell sind die GPUs beim extern angeforderten 27B-Modell;
unser Test hat die Standardkonfiguration nicht geändert. Die drei vorbereiteten
Strata-Profile sind weiterhin bytegleich. Embedding, TTS und ASR werden vom
LlamaSwap-Katalog als bereit gemeldet; ein neuer Funktionstest dieser Dienste
wurde nach der Unterbrechung nicht ausgeführt.

Für den geplanten vollen Vergleich fehlen vier Blöcke: Unsloth/Seed 2 neu,
GSQ/Seed 2, GSQ/Seed 3 und Unsloth/Seed 3. `resume.py` führt dafür den unveränderten
eingefrorenen Benchmark in ein neues separates `segment-N/` aus. Nach Abstimmung der
gemeinsamen GPU-Nutzung: Segment zusammenführen, zweite/dritte HA-Textcharge
prüfen, gepaarte Aufgaben-Clusterintervalle berechnen und den finalen Zustand
prüfen. Der vollständige Lauf umfasst dann 1032 Qualitäts- und 24 Tempo-Proben.

## Artefakte

- `interim-summary.json`: alle vorläufigen Zahlen.
- `results.jsonl`: 352 gültige Rohmessungen der ersten Paarung.
- `interim-graded-ha.jsonl`: HA-Antworten mit Text-/Aktions-/Read-Bewertung.
- `manifest.json`, `analysis-protocol.json`, `review-policy.md`: eingefrorene Eingaben und Bewertungsregeln.
- `interim-state.json`: aktueller, vorsichtig erhobener Laufzeitstatus.
- `README.md`: vollständiges Protokoll einschließlich Ausschlüssen und Wiederaufnahme.

## Subsequent cleanup, 2026-11-08

After the user paused Strata testing and requested storage cleanup, the Unsloth
weights and generated pack were removed. Actual filesystem free space increased
by 85,122,433,024 bytes (85.1 GB / 79.3 GiB). The three small generated launch
files were archived on AI Lab under the directory recorded in
`unsloth-cleanup-2026-11-08.json`. Shared GSQ, vision and MTP files were preserved;
all running container identities stayed unchanged and the 27B backend remained
ready. Serving configuration was not reloaded or changed. The catalog preset
remains as configuration metadata; its Unsloth preparation is now absent.

Benchmark results and excluded raw data remain intact. The earlier state checks
above describe their recorded measurement time. Testing remains paused. A future
Unsloth run requires downloading/preparing the candidate again before using the
existing benchmark harness.
