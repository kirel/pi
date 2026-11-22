# gpu-unlock: kontrollierter Strata-Vergleich

Ergebnis: Für dieses Strata-Profil bleibt gpu-unlock deaktiviert. Der deutliche
GEMM-Gewinn des ersten Tests überträgt sich bei vergleichbarem Engine-Plan nicht
auf einen belastbaren Decode-Vorteil. Die erste Schätzung von rund20% mehr Decode
war durch geänderte automatische Cache-Pläne konfundiert.

## Methode

Strata0.2.2/Engine0.1.47, offizielles Image und IQ3_XXS unverändert; zwei RTX3090
bei je250W, NVIDIA590.48.01. GPU2 ausgeschlossen. Normaler frischer Boot A,
einmaliger Unlock B, normaler Rückbau-Boot A2. Drei Messpaare in A/B, ein Paar A2;
identischer etablierter Korpus/Seeds,1024 Ausgabetokens,4K/64K-Warmups,
abwechselnde Reihenfolge und höchstens50°C Starttemperatur. Native Prüfungen
auf wiederverwendete Tokens und parallele Anfragen bestanden.

Explizit Prefill8192, Layer-Grenze24, Expertencache4600, adapt-every4.
Tatsächliche Cachebelegung nach jedem Engine-Neustart auf6885/5246Slots geprüft;
kein automatischer Prefill-Plan. Die zweite GPU wird weiterhin automatisch
bemessen, aber gleiche tatsächliche Belegung war eine harte Vergleichsbedingung.

## Ergebnisse (Tokens/s)

| Phase | A Median n=3 | B Median n=3 | A2 n=1 |
|---|---:|---:|---:|
| 4K Prefill | 524,7 | 704,2 | 488,7 |
| 4K Decode | 101,8 | 101,4 | 93,8 |
| 64K Prefill | 1571,1 | 1643,7 | 1269,9 |
| 64K Decode | 90,4 | 90,6 | 92,0 |

Decode-Median B/A: −0,39% bei4K und +0,22% bei64K.
Gepaarte Decode-Unterschiede:4K −2,18% bis+2,62%;64K −0,75% bis+1,57%.
Das zeigt keinen praktisch relevanten, konsistenten Decode-Gewinn.

Prefill-Median B/A: +34,2% / +4,6%, aber gepaart −3,9% bis+55,6% bei4K und
−40,0% bis+33,9% bei64K. Diese Streuung und A2 erlauben keinen stabilen
Prefill-Gewinn als Schlussfolgerung. OS-Dateicache, I/O, dynamische GPU-Takte
und generierte Sequenzen bleiben variabel. Drei Paare und ein A2-Paar sind
kein statistischer Äquivalenznachweis und kein Langzeitstabilitätstest.

GPU-Spitzentemperatur in A-Samples74°C, B75°C. In B wurde ein einzelner aktiver
SW-Thermal-Slowdown-Telemetrieeintrag aufgezeichnet; A hatte keinen. Die1-Hz-
Abtastung schließt kurze weitere Ereignisse nicht aus.

## Rückbau und Belege

Beide gpu-unlock-Pakete purged, DKMS/initramfs bereinigt, Test-GRUB entfernt.
Normalboot a1d8cf93-44e5-43f2-8d13-4b1c3feede9f ohne Unlock-Argumente/Modul;
NVIDIA590.48.01/250W unverändert. Originaler Launcher wiederhergestellt.
Launcher byte-identisch zum Backup. Native Chat-, HA-Nano- und HA-Hermes-
Rechenprobe bestanden (42); beide HA-Routen mit frischen Engine0.1.47-Aufrufen
belegt. Vision-Formen/Farben und OCR4827 bestanden. Vier Backends bereit,
Dashboard/Health, GPU-Zuordnung und ursprünglicher Konfigurations-Hash bestätigt.
Temporäre Wiederaufnahme gelöscht.

[Methodik und Rohdaten](../experiments/gpu-unlock/fixed-2026-10-28/README.md).
[Erster Test mit automatischen Plänen](gpu-unlock-benchmark-2026-10-28.md).
