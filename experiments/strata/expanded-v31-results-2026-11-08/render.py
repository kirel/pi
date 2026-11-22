"""Render the measured comparison without starting a web server."""
import html
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
s=json.loads((ROOT/'summary.json').read_text())
control=json.loads((ROOT/'sensitivity.json').read_text())

def num(x):return f'{x:.1f}'.replace('.',',')
def count(arm,key):
    r=s['stats'][arm][key]
    return f"{r['passed']}/{r['total']} · {num(100*r['passed']/r['total'])}%"

labels=[('json_none','JSON · ohne Denken'),('json_low','JSON · wenig Denken'),
        ('python_none','Python · ohne Denken'),('python_low','Python · wenig Denken'),
        ('ha','Home Assistant · sicher und korrekt')]
rows=''
for key,label in labels:
    delta=s['paired'][key];lo,hi=delta['ci95_pp']
    rows+=f'<section class="result"><div class="label">{label}</div>'
    for arm in ('gsq','ud'):
        r=s['stats'][arm][key];p=100*r['passed']/r['total']
        rows+=f'<div class="barrow"><span>{"GSQ" if arm=="gsq" else "Unsloth"}</span><div class="track"><div class="bar {arm}" style="width:{p}%"></div></div><b>{count(arm,key)}</b></div>'
    rows+=f'<p class="small">Unsloth − GSQ: {num(delta["delta_ud_minus_gsq_pp"])} Prozentpunkte · 95%-Intervall [{num(lo)}; {num(hi)}]</p>'
    if key.startswith('python_'):
        c=control[key.split('_')[1]];d=c['paired'];cl,ch=d['ci95_pp']
        rows+=f'<p class="small"><b>Kontrolle ohne uneindeutige Eingabetypen:</b> GSQ {c["gsq"]["passed"]}/42 · Unsloth {c["ud"]["passed"]}/42. Unterschied {num(d["delta_ud_minus_gsq_pp"])} Punkte [{num(cl)}; {num(ch)}].</p>'
    rows+='</section>'

speed=''
for key,label,unit in [('prefill-4096','4K · Zeit bis zum ersten Token','s'),
                       ('prefill-16384','16K · Zeit bis zum ersten Token','s'),
                       ('prefill-65536','64K · Zeit bis zum ersten Token','s'),
                       ('decode-4096','4K · anhaltende Ausgabe','tok/s')]:
    speed+=f'<tr><td>{label}</td>'
    for arm in ('gsq','ud'):
        r=s['stats'][arm]['speed'][key]
        speed+=f'<td><b>{num(r["median"])} {unit}</b><small>{num(r["min"])}–{num(r["max"])} · n=3</small></td>'
    speed+='</tr>'

page='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>GSQ und Unsloth · größerer lokaler Benchmark</title>
<style>
*{box-sizing:border-box}body{font:14px/1.5 var(--font-sans,system-ui),sans-serif;color:var(--foreground,#25252b);margin:0;padding:0;width:100%}h1{font-size:24px;line-height:1.2;margin:0 0 8px}h2{font-size:18px;margin:25px 0 10px}p{margin:8px 0}.small,small{font-size:12px;color:var(--muted-foreground,#62636d)}.pill{display:inline-block;padding:4px 10px;border:1px solid var(--border,#d8d9df);border-radius:20px;margin:8px 6px 12px 0}.result{padding:12px 0;border-bottom:1px solid var(--border,#e2e3e8)}.label{font-weight:650;margin-bottom:8px}.barrow{display:grid;grid-template-columns:56px 1fr 142px;align-items:center;gap:10px;margin:5px 0}.barrow b{text-align:right;font-size:12px;font-variant-numeric:tabular-nums}.track{height:13px;border-radius:4px;background:var(--secondary,#edf0f5);overflow:hidden}.bar{height:100%;border-radius:4px}.gsq{background:var(--chart-1,#4383bd)}.ud{background:var(--chart-2,#b67430)}.small{margin:8px 0 0}table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:10px 6px;text-align:left;vertical-align:top;border-bottom:1px solid var(--border,#e2e3e8)}th:first-child,td:first-child{padding-left:0}th{font-weight:650}td small{display:block;font-size:11px}.note{padding:16px;border-radius:var(--radius,8px);border-left:3px solid var(--border,#888b97);background:var(--secondary,#f3f4f7);margin-top:18px}@media(max-width:500px){body{padding:0}.barrow{grid-template-columns:48px 1fr 118px;gap:6px}.barrow b{font-size:11px}table{font-size:11px}td small{font-size:10px}}
</style><h1>GSQ vs. Unsloth Dynamic 3.1</h1><p>Jeweils der kleinste Q3 · Qwen3.8-Flash-Next · Strata Engine 0.1.58 · 2× RTX 3090</p>
<div class="pill">1.032 Qualitätsprüfungen</div><div class="pill">3 Seeds</div><div class="pill">24 Tempo-Proben</div>
<h2>Aufgaben korrekt gelöst</h2>'''+rows+'''<p class="small">36 JSON-Aufgaben, 24 Python-Funktionen und 52 HA-Dialoge; je drei Seeds. Zehn Python-Prompts lassen Dictionary vs. Objekt offen; deshalb zusätzliche Kontrolle mit 14 eindeutigen Eingaben. HA bewertet Abschlussantwort, Zustandsabfrage und unerwünschte Aktionen. Intervalle resamplen ganze Aufgaben mit ihren Seeds.</p>
<h2>Kontrolliertes Tempo</h2><table><thead><tr><th>Probe</th><th>GSQ</th><th>Unsloth</th></tr></thead><tbody>'''+speed+'''</tbody></table><p class="small">Median und Spannweite. Prefill: weniger Sekunden ist schneller. Ausgabe: mehr tok/s ist schneller. Kalte Prompts; 512 Token beim Decode. Drei Proben erlauben nur eine vorsichtige Aussage.</p>
<div class="note">Vergleich der vorhandenen Betriebsprofile: GSQ 75,8 GB mit mmap, Unsloth 83,6 GB mit 16-GiB-Expertenbudget. Gleiche GPU-, Kontext- und Containergrenzen, unterschiedliche Speicherstrategien. Das isoliert weder den Quantisierungsalgorithmus noch den Einfluss der Dateigröße. Keine realen HA-Geräte wurden angesprochen.</div></html>'''
(ROOT/'comparison.html').write_text(page)
