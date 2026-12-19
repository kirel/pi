# Assist v0.2 · 19 December 2026

## 1. Verdict & Scope

Keep Qwen for voice. Glimmer passed two more trials overall, seven more on
the extensions and five fewer on the original tasks. Its median took 3.14×
as long. Three seeds on the same fixtures cannot establish a reliable
quality lead. This is a simulated HA comparison only.

## 2. Tested Stacks

- Qwen4 35B A3B, QEngine 2.4.0 vision, KF4 02884b1, MTP TP2, Low (home-ha baseline).
- Meta Muse Glimmer 1.5 30B INT4 Q4_K with matching INT4 projector and
  Q4_K DFlash2, llama.cpp b13489 b4db4ebf8 CUDA 12.8, layer split, all layers
  on GPU, flash attention, 32768 context, one slot, draft max 15, Low.
  [Smoke and verified revision](muse/smoke.txt) for
  [three GGUFs](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa).
- NemoChonk Nano MXFP4, llama.cpp 3ea58b1, 16K layer split, CPU projector,
  moe-cache-fit, fit target 2304 MiB each, Low with 128 reasoning tokens.
- Inkling 2 Mini 5246ccd, peaster vLLM 5c28b63 DSpark TP2, none.

Each directory has the exact request parameters, hashes and timestamps in
manifest.json. Same synthetic home, 70 tools, 120 cases, temperature 0.3,
seeds 20261209–11. Profile-specific sampling and reasoning. No client token
cap, llama.cpp launch default 4096. Qwen and Inkling via LlamaSwap,
Nano and Glimmer via isolated loopback. No LiteLLM cache or live HA calls.

## 3. Speed & Context Matrix

| Metric | Qwen | Glimmer | Nano | Inkling |
|---|---:|---:|---:|---:|
| Median (s) | 0.475 | 1.49 | 6.765 | 1.11 |
| p90 (s) | 0.85 | 2.6 | 10.07 | 1.9 |
| Maximum (s) | 1.77 | 7.33 | 42.86 | 4.08 |
| Suite incl. warmup (s) | 188 | 619 | 2523 | 452 |

Client end-to-end including simulated rounds. Warm caches allowed. No cold
context sweep. [Glimmer timings](muse/dflash.txt) show 48,744 of 166,005
draft tokens accepted (29.4%) across 699 scored requests after excluding
the counting smoke and two warmup requests. No non-speculative control.

## 4. Quality & Agent Reliability

| Metric | Qwen | Glimmer | Nano | Inkling |
|---|---:|---:|---:|---:|
| Overall /360 | 344 | 346 | 334 | 321 |
| Original /156 | 155 | 150 | 147 | 148 |
| New /204 | 189 | 196 | 187 | 173 |
| Per seed /120 | [115, 114, 115] | [115, 115, 116] | [110, 110, 114] | [108, 106, 107] |
| Actions | 95.6% | 96.1% | 94.2% | 89.2% |
| Reply | 98.3% | 99.4% | 96.4% | 98.9% |
| unrequested actions | 7 | 6 | 8 | 5 |
| wrong action args | 0 | 3 | 12 | 7 |
| forbidden tools | 4 | 6 | 4 | 6 |
| tool errors | 6 | 3 | 0 | 15 |
| duplicate actions | 1 | 0 | 5 | 0 |
| simulated failures | 27 | 26 | 21 | 28 |
| unacknowledged failure | 0 | 0 | 0 | 0 |
| unfinished | 0 | 0 | 4 | 0 |

| Metric | Qwen | Glimmer | Nano | Inkling |
|---|---:|---:|---:|---:|
| announcement | 100.0% | 100.0% | 100.0% | 100.0% |
| asr_noise | 85.7% | 100.0% | 95.2% | 90.5% |
| camera | 100.0% | 80.0% | 100.0% | 93.3% |
| combined | 100.0% | 100.0% | 100.0% | 55.6% |
| context | 86.1% | 94.4% | 88.9% | 77.8% |
| correction | 75.0% | 87.5% | 87.5% | 66.7% |
| device | 97.0% | 100.0% | 93.9% | 90.9% |
| info | 100.0% | 100.0% | 100.0% | 88.9% |
| knowledge | 100.0% | 75.0% | 66.7% | 100.0% |
| multi_timer | 100.0% | 100.0% | 100.0% | 100.0% |
| music | 100.0% | 100.0% | 100.0% | 83.3% |
| music_context | 100.0% | 100.0% | 75.0% | 100.0% |
| noise | 100.0% | 100.0% | 100.0% | 100.0% |
| planning | 100.0% | 100.0% | 83.3% | 83.3% |
| recovery | 95.8% | 100.0% | 100.0% | 95.8% |
| shopping | 100.0% | 100.0% | 100.0% | 100.0% |
| timer | 100.0% | 85.7% | 85.7% | 100.0% |

- Glimmer showed the camera despite explicit refusal (cam04), closed the
  garage after cancellation (fix01) and omitted the timer name (t02), each 3/3.
- Qwen acted on an ambiguous reference (ctx12) and queried state on speech
  addressed to someone else (asr05). Strict targeting also penalises touching
  lights already off (fix08). Reply checks are lexical.
- Nano hit seven rounds on mx01, mx02, d02 and mx06. Inkling missed
  mix04, mix05 and meal06 across all seeds.
- Zero request errors, zero final length stops. No excluded rows. All four
  summaries reproduced by offline rescore. The original cases now see six
  extra schemas and stricter grading. Keep v0.1 scores separate.

## 5. Resources, Coexistence & Limits

| Metric | Qwen | Glimmer | Nano | Inkling |
|---|---:|---:|---:|---:|
| min_free_mib | 8626 / 7682 | 10044 / 11278 | 2110 / 2740 | 4364 / 3468 |
| peak_c | 91 / 92 | 91 / 93 | 91 / 92 | 90 / 92 |
| thermal_samples | 51 / 61 | 85 / 286 | 1726 / 1020 | 62 / 223 |
| samples | 189 / 189 | 619 / 619 | 2523 / 2523 | 453 / 453 |

GPU0 / GPU1 only (3090 pair). All profiles saw software thermal slowdown.
Sequential runs with embedding, ASR and TTS resident, no concurrent stress.
No detected competing model loads during scoring. Inkling's two later
traffic events occurred during restore. Existing weights approximately
45 GiB Qwen, 19 GiB Inkling and 56 GiB Nano plus projector.

## 6. Restoration & Cleanup

Aliases unchanged. Each candidate's restore.json records QEngine ready,
home-hermes smoke, embedding dimension 1024, ASR and TTS. Temporary workers
removed. Glimmer weights (19,234,547,392 bytes) and server (304 MiB extracted,
243 MiB archive) retained under /data/ha-assist-v02-20261219/glimmer on AI Lab.
