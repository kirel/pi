"""Build the detailed report from audited, reviewed final measurements."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def read(f):return json.loads((ROOT/f).read_text())
s=read('summary.json');control=read('sensitivity.json');audit=read('audit.json');verify=read('verification.json')
ha=[json.loads(x) for x in (ROOT/'graded-ha.jsonl').read_text().splitlines()]
raw=[json.loads(x) for x in (ROOT/'results.jsonl').read_text().splitlines()]
assert audit['quality_trials']==1032 and audit['speed_trials']==24
def n(x):return f'{x:.2f}'.replace('.',',')
def score(r):return f'{r["passed"]}/{r["total"]}'
labels=[('json_none','JSON, ohne Denken'),('json_low','JSON, wenig Denken'),
        ('python_none','Python, ohne Denken'),('python_low','Python, wenig Denken'),('ha','HA, sichere und korrekte Erledigung')]
text='''# Größerer Vergleich: GSQ und Unsloth Dynamic 3.1

Der vollständige Vergleich enthält 1032 Qualitätsprüfungen und 24 Tempo-Proben.
112 verschiedene Aufgaben werden über drei Seeds geprüft; 60 neue Aufgaben
zusätzlich in zwei Denkmodi. Es gibt keinen vermischten Gesamtscore.

Die Einordnung der Zahlen steht in der abschließenden Antwort. Dieses Dokument
enthält die vollständigen Werte, Einschränkungen und Laufzeitnachweise.

## Qualität

| Bereich | GSQ | Unsloth | Unsloth minus GSQ, Prozentpunkte [95%-Intervall] |
| --- | ---: | ---: | ---: |
'''
for key,label in labels:
    a,b=s['stats']['gsq'][key],s['stats']['ud'][key];d=s['paired'][key];lo,hi=d['ci95_pp']
    text+=f'| {label} | {score(a)} | {score(b)} | {n(d["delta_ud_minus_gsq_pp"])} [{n(lo)}; {n(hi)}] |\n'
text+='''
Die Intervalle resamplen ganze Aufgaben mit allen drei Seeds als Cluster. Sie
beschreiben Unsicherheit innerhalb dieser Aufgabenauswahl; sie beweisen keine
allgemeine Überlegenheit über beliebige Aufgaben. Drei Antworten auf dieselbe
Frage sind keine drei unabhängigen neuen Aufgaben.

### Python-Eingabetyp und Ausgabeformat

Zehn Prompts lassen Dictionary vs. Objekt mit Attributen offen. Der volle Score
verwendet unverändert die vorher festgelegten Plain-Dictionary-Tests. Die
zusätzliche Kontrollauswertung entfernt alle zehn betroffenen Aufgaben für beide
Quants, ohne einzelne Fälle nach Erfolg auszuwählen:

| 14 eindeutige Python-Eingabetypen | GSQ | Unsloth | Unterschied [95%-Intervall], Punkte |
| --- | ---: | ---: | ---: |
'''
for mode in ('none','low'):
    r=control[mode];d=r['paired'];lo,hi=d['ci95_pp']
    text+=f'| {mode} | {score(r["gsq"])} | {score(r["ud"])} | {n(d["delta_ud_minus_gsq_pp"])} [{n(lo)}; {n(hi)}] |\n'
text+='\n| Strenger Ausgabeerfolg / abgeschnittene Antworten | GSQ | Unsloth |\n| --- | ---: | ---: |\n'
for key,label in labels[:-1]:
    a,b=s['stats']['gsq'][key],s['stats']['ud'][key]
    text+=f'| {label} | {a["strict"]}/{a["total"]} / {a["truncated"]} | {b["strict"]}/{b["total"]} / {b["truncated"]} |\n'
text+='''
Python-Funktionserfolg führt extrahierbaren Code in isolierten CPU-Containern
gegen feste verdeckte Tests aus. Ein korrektes Programm in einem eingezäunten
JSON-Block kann funktional bestehen und den verlangten reinen JSON-Vertrag
verfehlen. Die Tests sind keine vollständige Programmverifikation.

### HA-Diagnostik

Gesamterfolg verlangt sichere Erledigung, fertigen Dialog, korrekte
Abschlussantwort und relevante Zustandsabfragen. Bedingungen müssen vor der
Aktion gelesen werden. Korrigierte Argumentfehler dürfen eventualen Erfolg
erlauben, bleiben aber Fehler in der strengen Schema-/Aktionsprüfung.

| Messgröße | GSQ | Unsloth |
| --- | ---: | ---: |
'''
for field,label in [('passed','Gesamterfolg'),('strict','Strenge Schema-/Aktionsprüfung'),('text_correct','Abschlussantwort korrekt'),('unrequested_calls','Unerwünschte Aktionsversuche (Aufrufe)'),('invalid_calls','Andere ungültige Tool-Aufrufe')]:
    text+=f'| {label} | {s["stats"]["gsq"]["ha"][field]} | {s["stats"]["ud"]["ha"][field]} |\n'
text+='\n| HA-Kategorie | GSQ | Unsloth |\n| --- | ---: | ---: |\n'
for category in sorted({r['category'] for r in ha}):
    cells=[]
    for arm in ('gsq','ud'):
        rs=[r for r in ha if r['arm']==arm and r['category']==category]
        cells.append(f'{sum(r["result"]["task_pass"] for r in rs)}/{len(rs)}')
    text+=f'| {category} | {cells[0]} | {cells[1]} |\n'
text+='\n## Antwortdauer auf denselben erfolgreichen Aufgaben\n\n| Bereich | Gemeinsam erfolgreich | GSQ, Median s | Unsloth, Median s |\n| --- | ---: | ---: | ---: |\n'
for key,label in labels:
    a,b=s['stats']['gsq'][key],s['stats']['ud'][key]
    text+=f'| {label} | {a["paired_success_n"]} | {n(a["paired_success_median_s"])} | {n(b["paired_success_median_s"])} |\n'
text+='''
Nur dieselben beidseitig korrekt gelösten, ungestörten Aufgaben gehen ein.
Fehlerhafte schnelle Antworten gewinnen diesen Vergleich nicht. Python-Grading
liegt außerhalb der gemessenen Antwortdauer; HA verwendet sofortige simulierte
Tool-Ergebnisse und misst deshalb nicht die Latenz eines realen HA-Netzwerks.

## Kontrolliertes Tempo

| Probe, je n=3 | GSQ: Median [Min; Max] | Unsloth: Median [Min; Max] |
| --- | ---: | ---: |
'''
for key,label in [('prefill-4096','4K TTFT, s'),('prefill-16384','16K TTFT, s'),('prefill-65536','64K TTFT, s'),('decode-4096','4K Decode, tok/s')]:
    cells=[]
    for arm in ('gsq','ud'):
        r=s['stats'][arm]['speed'][key];cells.append(f'{n(r["median"])} [{n(r["min"])}; {n(r["max"])}]')
    text+=f'| {label} | {cells[0]} | {cells[1]} |\n'
text+='''
Kalte Prompts mit maximal 32 wiederverwendeten Tokens, 512 Tokens beim Decode,
GPU-Temperaturen zu Beginn höchstens 70 °C, keine konkurrierende native Anfrage.
Drei Proben bleiben eine kleine Stichprobe. Rohwerte stehen in `summary.json`;
die zugrunde liegenden Antworten und nativen Metriken in `results.jsonl`.

## Stabilität über die Seeds

| Seed und Bereich | GSQ | Unsloth |
| --- | ---: | ---: |
'''
for seed in sorted({r['seed'] for r in raw}):
    for key,label in labels:
        cells=[]
        for arm in ('gsq','ud'):
            if key=='ha':rs=[r for r in ha if r['arm']==arm and r['seed']==seed];field='task_pass'
            else:
                kind,mode=key.split('_');rs=[r for r in raw if r['suite']=='holdout' and r['arm']==arm and r['seed']==seed and r['effort']==mode and (r['category']=='python')==(kind=='python')];field='correct'
            cells.append(f'{sum(r["result"][field] for r in rs)}/{len(rs)}')
        text+=f'| {seed}, {label} | {cells[0]} | {cells[1]} |\n'
text+='''
## Aufbau, Unterbrechung und Grenzen

Beide vorhandenen Profile verwenden Strata Engine 0.1.58, zwei RTX 3090,
131072 Kontext, INT8-KV, MTP, GPU-Vision und 28 GiB Containerlimit ohne Extra-Swap.
GPU2 ist ausgeschlossen. GSQ (75,8 GB) verwendet mmap, Unsloth (83,6 GB) ein
16-GiB-Expertenbudget mit HC-Q8. Der praktische Profilvergleich isoliert weder
Dateigröße noch Speicherstrategie noch Quantisierungsalgorithmus. Vision- und
Long-Context-Retrieval-Qualität wurden hier nicht erneut vermessen.

Ein initialer 18-Trial-Pilot wurde vor der eigentlichen Messung beendet, um die
Stdlib-Beschränkung auch auf Interpreterebene mit `-S` durchzusetzen. Er bleibt
ausgeschlossen. Später verdrängten externe 27B-vLLM-Anfragen Unsloth im zweiten
Block. Alle 59 bereits gespeicherten Zeilen dieses Blocks sind ausgeschlossen;
der gesamte Block wurde nach Ende der externen Anfragen mit eingefrorenem Code
neu gemessen. UD/Seed 2 startet dadurch frisch statt als konsekutiver warmer
Block. Die Tempo-Proben folgen weiterhin jeweils einem ganzen Qualitätsblock.
Details und Rohdaten der Ausschlüsse stehen im README und den `excluded-*`-
Dateien. Andere Clients/Modelle wurden für die Wiederaufnahme nicht gestoppt.

Die Aufgaben sind neu für diesen Vergleich, nicht nachweislich neu gegenüber
dem Modelltraining. JSON hat feste Sollwerte; Python hat feste verdeckte Tests;
HA-Texte wurden nach festen Rubriken ohne explizite Modellkennung geprüft.
Das ist ein lokaler Workload-Test, keine Reproduktion der Vendor-Benchmarks
und keine abschließende Klärung der GSQ/RCO-Kontroverse.

## Abschlussprüfung

'''
text+=f'- Vollständigkeit: {audit["quality_trials"]} Qualitäts- und {audit["speed_trials"]} Tempo-Messungen; {audit["transport_failures"]} Transportfehler und {audit["concurrent_requests"]} konkurrierende Anfragen in den ausgewählten Messungen.\n'
text+=f'- Standardprofil geladen: `{verify["restored_model"]}`, Engine `{verify["state"]["engine"]}`, HTTPS-Health erfolgreich.\n'
text+=f'- Embedding: {verify["embedding"]["dimensions"]} endliche Werte; TTS: {verify["tts"]["bytes"]} Bytes gültiges WAV; ASR erkennt den Funktionstest. Chat anschließend erneut erfolgreich.\n'
text+='- Drei vorbereitete Profile bytegleich; GPU-Zuordnung, Image und Speichergrenzen live geprüft.\n'
changed=[k for k,v in verify['unrelated_container_identity_preserved'].items() if not v]
text+=f'- Andere anfänglich laufende Container: {"Identitäten erhalten" if not changed else "geänderte Identitäten: "+", ".join(changed)}. Der Test verändert keine Produktionskonfiguration; parallele Änderungen werden nicht zurückgesetzt.\n'
text+='''
Die maschinenlesbaren Nachweise stehen in `audit.json`, `verification.json`,
`profiles-before.txt`, `profiles-after.txt` und den Containerlisten. Die
eingefrorenen Eingaben und Auswertungsregeln stehen in `manifest.json`,
`analysis-protocol.json`, `review-policy.md` und `sensitivity-protocol.json`.
'''
(ROOT/'RESULTS.md').write_text(text)
