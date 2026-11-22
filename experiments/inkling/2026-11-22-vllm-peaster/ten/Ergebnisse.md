# End-to-End-Ergebnisse

Pro Zelle stehen vollständig bestandene Läufe, Median und in Klammern die mittleren 50 Prozent der Laufzeiten in Sekunden. Alle Zeiten enthalten beide Turns und die Werkzeuge, auch bei Fehlversuchen.

| Aufgabe | Qwen TP2 | Inkling NInfer | Inkling vLLM TP2 |
|---|---:|---:|---:|
| Code | 10/10 · 17,7 (15,8–19,7) | 7/10 · 7,2 (7,0–7,5) | 6/10 · 17,5 (16,4–19,2) |
| Nachschlagen | 10/10 · 16,6 (13,0–18,5) | 10/10 · 4,9 (4,3–5,5) | 10/10 · 14,1 (12,7–15,3) |
| Buchungen | 1/10 · 84,1 (67,1–128,3) | 6/10 · 23,7 (18,9–25,9) | 4/10 · 28,0 (24,9–30,9) |
| Ablaufplanung | 2/10 · 110,3 (58,8–146,6) | 9/10 · 246,8 (52,9–273,0) | 8/10 · 64,8 (35,9–156,6) |
| Berechtigungen | 2/10 · 48,8 (34,3–64,2) | 10/10 · 17,3 (16,5–21,7) | 10/10 · 27,3 (22,6–30,0) |
| Telemetrie | 0/10 · 68,4 (55,3–92,1) | 1/10 · 31,7 (27,0–34,4) | 1/10 · 28,9 (27,7–38,3) |

| Vier schwierige Aufgaben | Strikt bestanden | Richtige Ergebnisobjekte in beiden Antworten, Zusatztext erlaubt¹ |
|---|---:|---:|
| Qwen | 5/40 | 28/40 |
| Inkling NInfer | 26/40 | 27/40 |
| Inkling vLLM | 23/40 | 23/40 |

¹ Der tolerante Prüfer sucht die Sollwerte als JSON-Objekte innerhalb der Antworten. Valide Tool-Argumente bleiben Voraussetzung. Diese Auswertung erkennt zusätzliche Erklärungen, ersetzt aber keine menschliche Prüfung auf Widersprüche im Freitext.

Gemessen am AI Lab. Zehn verschiedene Eingaben je neuem Aufgabentyp, identische Eingabe pro Seed über die drei Setups. Bei Code und Nachschlagen bleibt die Eingabe gleich und nur der Seed wechselt. Die Reihenfolge der Setups war fest.
