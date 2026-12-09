# Qwen4-35B-A3B mit QEngine TP2 auf zwei RTX 3090

## 1. Ergebnis

HA 48/52, Hermes 18/18. Beide GPUs tragen den Tensor-Parallel-Worker über PCIe. Vergleichsdaten der früheren Läufe stehen in [den Charts](vergleich.html).

## 2. Getestete Stacks

QEngine v1.7.3 Vision, KF4-Experten, Dense INT8, MTP aktiv, ein Slot, 131.072 Kontexttokens, FP8-KV. Beide RTX 3090 laufen mit PCIe 4.0 ×8. Kein Peer-Zugriff, QEngine misst für die langsamere Hostverbindung 12,2 GB/s. Prefill und Decode verwenden Host-Speicher für den Austausch. Das KV-Archiv war deaktiviert. Die historischen Stacks verwenden andere Quants, Cache-Einstellungen und Decoder. Eine NVLink-Gegenmessung fehlt.

[Modellrevision](https://huggingface.co/bpx03/Qwen4-35B-A3B-KF4-DenseINT8-QEngine/tree/c4320d87daea0993c6f468daea9c14de5b4826bb) · [QEngine-Modellhandbuch](https://github.com/bpx03/QEngine/blob/v1.7.3/docs/models/qwen4-35b-a3b.md)

## 3. Serving und Kontext

Median gültiger Messungen. TTFT umfasst auch Reasoning. Warm bezeichnet die unmittelbare Wiederholung.

| Test | n | TTFT s | Erster sichtbarer Token s | Client tok/s | Engine tok/s | Cachetokens |
|---|---:|---:|---:|---:|---:|---:|
| cold-16384-low | 3 | 2.6 | 2.6654 | 328.77 | 343.0 | 0 |
| cold-16384-none | 3 | 2.6172 | 2.6172 | 257.06 | 388.4 | 0 |
| cold-4096-low | 3 | 0.7081 | 0.799 | 326.33 | 341.6 | 0 |
| cold-4096-none | 3 | 0.7396 | 0.7396 | 303.87 | 452.2 | 0 |
| cold-65536-low | 3 | 10.1215 | 10.2007 | 331.2 | 339.5 | 0 |
| cold-65536-none | 3 | 10.2332 | 10.2332 | 214.66 | 300.6 | 0 |
| decode-4096-low | 3 | 0.7269 | 2.5704 | 242.21 | 242.7 | 0 |
| decode-4096-none | 3 | 0.7621 | 0.7621 | 172.78 | 173.1 | 0 |
| warm-16384-low | 3 | 2.5533 | 2.688 | 291.77 | 297.8 | 0 |
| warm-16384-none | 3 | 2.5532 | 2.5532 | 235.91 | 329.6 | 0 |

## 4. Qualität und Agenten

Gateway-Smokes: {'responses_bridge': True, 'mode_low': True, 'mode_none': True, 'tool_roundtrip': True, 'vision_smoke': True}. HA mit Seed 20261123, 52 Fixture-Fälle. Qwen High, 32.768 Ausgabetokens pro Aufruf, Temperatur 1, top_p 0,95, top_k 20. 1 Fälle mit unangeforderter Aktion, 2 Schemafehler. 0 Tokenlimit-Treffer bei 117 Backend-Antworten. Ohne regulären Abschluss: ['compound-7']. Rubrikfehler: compound-1, compound-7, state-0, state-6.

Hermes: 1 ungewertete Warmups, 0 Infrastrukturausschlüsse. Gleiche disposablen Zwei-Turn-Aufgaben wie beim Q6-Lauf. Je Turn zehn Iterationen und 360 Sekunden. Einzelwerte und HTTP-Endgründe in den JSONL-Dateien.

## 5. Ressourcen und Voice

Minimum freier VRAM GPU0/GPU1: [8642, 7636] MiB. Maximale Temperaturen: [91, 92] °C. 64K und langer Kontext: [{'kind': 'needle_concurrent', 'found': True, 'seconds': 10.1197, 'companions': {'tts_s': 0.837, 'tts_bytes': 117084, 'asr_s': 0.184, 'embed_s': 0.028, 'embed_dim': 1024, 'overlapped_with_llm': True, 'asr_ok': True}}, {'kind': 'needle_120k', 'found': True, 'seconds': 18.8544, 'companions': None}]. GPU2 war dem Worker nicht zugänglich.

## 6. Wiederherstellung und Artefakte

Produktive Inkling- und Sprachpfade nach dem Entfernen des Workers funktional geprüft: {'home_hermes': True, 'asr': True, 'tts': True, 'embedding': 1024, 'running': ['Inkling-2-Mini-vLLM', 'qwen3-embedding', 'qwen3-tts', 'whisper-large-v3-turbo-q8-crispasr']}. Das Modell bleibt mit 46.150.147.529 Bytes auf dem AI Lab für weitere Läufe. Der erste Smoke mit unvollständiger Gateway-Testkonfiguration ist ausgeschlossen.

Manifest, Hashes, bereinigte Rohmetriken und Ressourcenmessungen liegen neben diesem Bericht.
