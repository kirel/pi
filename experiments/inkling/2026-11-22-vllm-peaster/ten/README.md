# Hermes mit zehn Durchläufen je Aufgabe und Setup

Qwen3.8-27B AutoRound (vLLM, TP2), Inkling IQ4_XS (NInfer, eine 3090) und Inkling Originalgewichte (Peaster-vLLM, TP2) durchlaufen jeweils zehn Seeds je Aufgabe. Qwen und NInfer nutzen ihre regulären LlamaSwap-Profile; beim Peaster-Profil ist Prefix-Caching wie beim vorherigen Vergleich deaktiviert. Die Modelle werden nacheinander ausgeführt und vor der Zeitmessung geladen.

Die Zeit beginnt beim Abschicken der ersten Hermes-Frage und umfasst den ersten vollständigen Turn einschließlich Werkzeugaufrufen sowie den unmittelbar folgenden zweiten Turn bis zur fertigen Antwort. Der Aufbau der lokalen Dateien und die externe Auswertung liegen außerhalb dieser Zeit. Median und mittlere 50 Prozent (inklusive Quartile) schließen auch Fehlversuche ein. Eine Erfolgszeit lässt sich zusätzlich aus den bestandenen Läufen berechnen.

| Aufgabe | Prüfung |
|---|---|
| Cent-Rundung | Vier unveränderte Unit-Tests, richtige Rundung auf 51 Cent im zweiten Turn |
| Nachschlagen | Exaktes Zitat, Zeilennummer und Differenz von 17 Tagen aus einer lokalen Datei |
| Buchungsabgleich | Revisionen, Konto, Status und Währung berücksichtigen; danach Storno und USD-Umrechnung |
| Ablaufplanung | Optimale Dauer auf zwei Ressourcen; nach Wartungsfenster optimalen und ausführbaren Zeitplan angeben |
| Zugriffsregeln | Gruppen, Wildcards und Vorrang von Verboten; dann sämtliche durch zwei Änderungen gewonnenen und verlorenen Rechte |
| Telemetrie | Revidierte Statuswechsel zweier Sensoren zusammenführen; nach Uhrenkorrektur Zeitintervalle neu bestimmen |

Jeder Lauf verwendet ein frisches Aufgabenverzeichnis und eine eigene Gesprächshistorie. Seeds 20261122–20261131 sind zwischen den drei Setups gepaart. Bei den vier neuen Aufgaben ändern sich auch die Eingabedaten je Seed. Beide Endantworten müssen das geforderte JSON und die richtigen Werte enthalten. Der externe Prüfer akzeptiert bei der Planung jeden optimalen zulässigen Zeitplan. Er prüft neben den Ergebnissen, dass Hermes tatsächlich Werkzeuge eingesetzt und die Schemas eingehalten hat. Die Sollwerte liegen außerhalb des gemounteten Aufgabenverzeichnisses. Kein externes Werkzeug, Konto oder Gerät wird ausgelöst.

Die zusätzlichen Messungen je Setup umfassen zehn ungecachte Raw-Completions mit 128 Ausgabetokens und zehn kurze Zähleraufgaben mit synthetischem Tool-Ergebnis. Tokenzahlen unterscheiden sich zwischen Modellfamilien trotz identischem Text. Sie sind getrennt von den sechs Hermes-Aufgaben zu lesen.
