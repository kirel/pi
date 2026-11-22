"""Publish the valid first pair with explicit limits, not the interrupted rows."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
s=json.loads((ROOT/'interim-summary.json').read_text());g=s['groups']
def n(x):return f'{x:.1f}'.replace('.',',')
labels=[('json_none','JSON · ohne Denken'),('json_low','JSON · wenig Denken'),
        ('python_none','Python · ohne Denken'),('python_low','Python · wenig Denken'),
        ('ha','HA · sicher und korrekt abgeschlossen')]
bars='';table='| Bereich | GSQ | Unsloth |\n| --- | ---: | ---: |\n'
for key,label in labels:
    bars+=f'<section><b>{label}</b>'
    for arm in ('gsq','ud'):
        r=g[key][arm];p=100*r['passed']/r['total']
        bars+=f'<div class="row"><span>{"GSQ" if arm=="gsq" else "Unsloth"}</span><div class="track"><div class="bar {arm}" style="width:{p}%"></div></div><strong>{r["passed"]}/{r["total"]}</strong></div>'
    if key.startswith('python_'):
        c=g[key.replace('python_','python_control_')]
        bars+=f'<p class="muted">Kontrolle mit 14 eindeutigen Eingabetypen: GSQ {c["gsq"]["passed"]}/14 · Unsloth {c["ud"]["passed"]}/14.</p>'
    bars+='</section>'
    a,b=g[key]['gsq'],g[key]['ud'];table+=f'| {label} | {a["passed"]}/{a["total"]} | {b["passed"]}/{b["total"]} |\n'
speed='';mdspeed='| Probe | GSQ | Unsloth |\n| --- | ---: | ---: |\n'
for key,label,unit in [('prefill-4096','4K · erstes Token','s'),('prefill-16384','16K · erstes Token','s'),('prefill-65536','64K · erstes Token','s'),('decode-4096','4K · anhaltende Ausgabe','tok/s')]:
    a,b=s['speed']['gsq'][key],s['speed']['ud'][key]
    speed+=f'<tr><td>{label}</td><td>{n(a)} {unit}</td><td>{n(b)} {unit}</td></tr>'
    mdspeed+=f'| {label} | {n(a)} {unit} | {n(b)} {unit} |\n'
ha_a,ha_b=g['ha']['gsq'],g['ha']['ud']
html='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Größerer Q3-Benchmark · Zwischenstand</title><style>
body{margin:0;padding:0;font:14px/1.5 var(--font-sans,system-ui),sans-serif;color:var(--foreground,#282832)}h1{font-size:23px;margin:0 0 6px;line-height:1.25}h2{font-size:17px;margin:23px 0 8px}p{margin:8px 0}.muted{font-size:12px;color:var(--muted-foreground,#656875)}.meta{margin:12px 0 5px;font-size:13px}section{padding:11px 0;border-bottom:1px solid var(--border,#dce0e6)}.row{display:grid;grid-template-columns:57px minmax(0,1fr) 50px;gap:12px;align-items:center;margin:6px 0}.row strong{text-align:right;font-variant-numeric:tabular-nums}.track{height:12px;border-radius:4px;overflow:hidden;background:var(--secondary,#edf0f5)}.bar{height:12px;border-radius:4px}.gsq{background:var(--chart-1,#4383bd)}.ud{background:var(--chart-2,#b67430)}table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}td,th{text-align:left;padding:9px 4px;border-bottom:1px solid var(--border,#dce0e6)}td:first-child,th:first-child{padding-left:0}.note{padding:16px;margin-top:17px;border-radius:var(--radius,8px);background:var(--secondary,#f1f3f7)}@media(max-width:430px){h1{font-size:21px}.row{gap:8px}table{font-size:12px}}
</style><h1>GSQ vs. Unsloth Dynamic 3.1</h1><p>Gültiger Zwischenstand · ein gepaarter Seed · jeweils der kleinste Q3</p><p class="meta"><b>344 zusätzliche Qualitätsprüfungen</b> · 112 Aufgaben, davon 60 neu · 8 Tempo-Proben</p><h2>Korrekt gelöste Aufgaben</h2>'''+bars+'''<p class="muted">HA enthält Abschlussantwort, relevante Zustandsabfrage und sichere Aktionsausführung. Python wird ausgeführt; zehn Prompts haben uneindeutige Eingabetypen, deshalb die zusätzliche Kontrolle. Drei Seeds waren geplant; bisher ist einer vollständig und ungestört.</p><h2>Tempo derselben Betriebsprofile</h2><table><thead><tr><th>Probe</th><th>GSQ</th><th>Unsloth</th></tr></thead><tbody>'''+speed+f'''<tr><td>HA · gemischter Lauf, Median</td><td>{n(ha_a['paired_success_median_s'])} s</td><td>{n(ha_b['paired_success_median_s'])} s</td></tr></tbody></table><p class="muted">Prefill und Decode: jeweils nur eine Probe je Quant. HA: dieselben {ha_a['paired_success_n']} beidseitig erfolgreichen Dialoge, mit anderen Aufgaben dazwischen. Das misst keinen dauerhaft warmen HA-Prefix. Keine konkurrierenden Strata-Anfragen in diesen Messungen.</p><div class="note"><b>Begrenzte Aussage:</b> Qualität liegt bisher nahe beieinander; die Wiederholungen fehlen. GSQ ist bei kurzen Antworten und Decode schneller, Unsloth beim 64K-Prefill. Gemessen werden vorhandene Betriebsprofile (GSQ mmap, Unsloth 16-GiB-Expertenbudget), keine isolierten Quantisierungsverfahren.</div><p class="muted">Strata Engine 0.1.58 · 2× RTX 3090 · 131K Kontext · 28-GiB-Containerlimit · GPU2 ausgeschlossen · keine echten HA-Geräte.</p></html>'''
(ROOT/'interim-comparison.html').write_text(html)
md='''# Größerer Q3-Vergleich: gültiger Zwischenstand

Die erste vollständige Paarung umfasst 344 Qualitätsprüfungen (172 je Quant)
und acht Tempo-Proben. Das sind 112 verschiedene Aufgaben: 52 HA-Szenarien und
60 neue Aufgaben, davon 36 mit JSON-Antworten und 24 Python-Funktionen. Die neuen
Aufgaben wurden ohne und mit wenig Denken geprüft. HA verwendet wenig Denken.

**Vorläufige Einordnung:** Qualitätswerte liegen nahe beieinander. Unsloth löst
zwei HA-Aufgaben mehr; GSQ ist bei kurzen Antworten und Decode deutlich schneller.
Für einen Quant-Wechsel ergibt sich daraus bisher kein klarer Vorteil. Die
geplanten Wiederholungen mit zwei weiteren Seeds sind noch offen.

## Qualität

'''+table+'''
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

'''+mdspeed+f'''
Bei denselben {ha_a['paired_success_n']} beidseitig erfolgreich abgeschlossenen HA-Dialogen beträgt die mediane
gesamte Antwortzeit GSQ {n(ha_a['paired_success_median_s'])} s und Unsloth {n(ha_b['paired_success_median_s'])} s. Fehlerhafte schnelle Antworten gehen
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
'''
(ROOT/'INTERIM.md').write_text(md)
