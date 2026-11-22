# gpu-unlock A/B-Test auf den beiden RTX 3090

**Nachtrag:** Der [kontrollierte Folgetest](gpu-unlock-controlled-benchmark-2026-10-28.md)
zeigt keinen relevanten Decode-Gewinn. Die hier beschriebenen Strata-Gewinne
sind durch automatische Cache-Pläne konfundiert; Unlock bleibt deaktiviert.

**A/B/A2-Messungen abgeschlossen; Unlock vollständig zurückgebaut.**
Matrixdurchsatz gewinnt reproduzierbar über den Bootwechsel, Strata-Decode zeigt
höhere Werte unter B. Prefill ist durch unterschiedliche automatische Cache-Pläne
konfundiert. Keine dauerhafte Aktivierung empfohlen auf Basis dieses Tests allein.

Strata 0.2.2 / Engine 0.1.47, IQ3_XXS, zwei RTX 3090 mit je 250 W,
unveränderte Modellkonfiguration. GPU2 wird nicht benutzt.

Baseline nach identischen 4K-/64K-Aufwärmläufen, jeweils drei Messungen,
1.024 Ausgabetokens und Starttemperatur höchstens 50 °C:

| Kontext | Prompt-Verarbeitung, Median | Ausgabe, Median |
|---|---:|---:|
| 4K | 258,3 Tokens/s | 80,4 Tokens/s |
| 64K | 573,0 Tokens/s | 80,5 Tokens/s |

GEMM (8192², fünf CUDA-Event-Messungen pro Datentyp, Median):

| GPU | Datentyp | A TFLOPS | B TFLOPS | Veränderung |
|---|---|---:|---:|---:|
| 0 | FP16 | 57,3 | 75,8 | +32,4 % |
| 0 | BF16 | 58,7 | 80,6 | +37,3 % |
| 0 | TF32 | 32,8 | 47,1 | +43,4 % |
| 1 | FP16 | 56,8 | 76,3 | +34,2 % |
| 1 | BF16 | 58,9 | 78,9 | +34,0 % |
| 1 | TF32 | 32,9 | 48,3 | +46,7 % |

Alle sechs separaten 512²-Genauigkeitsprüfungen gegen CPU-Float64 bestanden;
ihre Ausgabe-Hashes sind zwischen A und B identisch. Das ist kein umfassender
Modellqualitätstest. A2 liegt für alle sechs Matrixwerte wieder innerhalb von 1 % der A-Baseline;
auch die A2-Genauigkeits-Hashes stimmen exakt überein.

Wichtiger Störfaktor für Strata: Der Neustart änderte den von der automatischen
Prefill-Planung erkannten RAM-/Dateicache-Spielraum von 7,8 auf 25,3 GiB.
Auch der GPU-Expertencache änderte sich von 19,6 auf 19,8 GiB. Gleiche
Startargumente garantieren deshalb hier nicht denselben effektiven Ausführungsplan.
A/B-Strata-Differenzen dürfen nicht vollständig dem Unlock zugeschrieben werden;
A2 erkennt 22,7 GiB Dateicache-Spielraum und 19,7 GiB GPU-Expertencache;
auch A2 hat damit einen anderen effektiven Plan als B.
Die jeweiligen Plan-Auszüge liegen bei den Rohdaten.

Getestet wird gpu-unlock 2.0.0, Commit
`1fc6d628c49c7fba34ef3a2e7f758700d35ce890`, im einmaligen GRUB-Testeintrag.
NVIDIA bleibt 590.48.01. Nur `0000:01:00.0` und `0000:02:00.0` sind Zielgeräte.
Testpakete und GRUB-Eintrag wurden nach B entfernt, beide initramfs sind sauber.
Der normale Neustart und die A2-Kontrolle sind abgeschlossen.

[Methodik, Skripte und Rohdaten](../experiments/gpu-unlock/README.md).
[Fortsetzungszustand](../experiments/gpu-unlock/RESUME.md).

## Strata-Ergebnisse und Grenzen

| Kontext / Phase | A (Median n=3) | B (Median n=3) | A2 (n=1) |
|---|---:|---:|---:|
| 4K Prefill Tokens/s | 258,3 | 846,2 | 310,4 |
| 4K Decode Tokens/s | 80,4 | 102,5 | 85,6 |
| 64K Prefill Tokens/s | 573,0 | 501,6 | 794,6 |
| 64K Decode Tokens/s | 80,5 | 99,5 | 82,6 |

B-Decode liegt gegenüber A2 rund 20 % höher. Das ist ein positiver Hinweis im
realen Betrieb, aber kein isolierter kausaler Nachweis: Cache-Pläne, dynamische
Expertentreffer und erzeugte Sequenzen können abweichen; A2 umfasst nur ein Paar.
Die großen Prefill-Unterschiede dürfen nicht als Unlock-Gewinn ausgewiesen werden.
Keine festen GPU-Takte, kein Langzeitstabilitäts- oder umfassender Qualitätstest.

Höchste GPU-Temperatur der B-Samples 86 °C, A 79 °C. Kein aktiver
SW-Thermal-Slowdown-Eintrag in der 1-Hz-Telemetrie; kurzzeitige Ereignisse sind damit
nicht ausgeschlossen. Alle nativen Cache-/Parallelitätsprüfungen bestanden.

## Rückbau

Beide Testpakete purged, DKMS-Module beider Kernel und initramfs-Hooks entfernt,
GRUB-Testeintrag entfernt. Ursprüngliche GRUB-Konfiguration byte-identisch.
Normaler Boot `bcaa5b01-788b-461e-acda-98916c4e32e1`, keine Unlock-Bootargumente,
kein geladenes Unlock-Modul; NVIDIA 590.48.01 und 250-W-Limits unverändert.
GPU2 war von Unlock und Benchmarks ausgeschlossen.

## Abschlussprüfung

Native Chat-, HA-Nano- und HA-Hermes-Rechenprobe bestanden (42), beide HA-Routen
mit frischem Strata-Backend-Aufruf auf Engine0.1.47 belegt. Vision-Formen/Farben und
OCR4827 bestanden. Dashboard/Health, vier laufende Backends, unveränderter
Konfigurations-Hash und GPU-Zuordnung bestätigt. Temporäre Fortsetzung gelöscht.
Rohdaten und Clientbelege: `experiments/gpu-unlock/results-2026-10-28/`.
