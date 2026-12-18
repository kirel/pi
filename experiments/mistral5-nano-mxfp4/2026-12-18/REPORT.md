# Mistral 5 Nano MXFP4 standard benchmark, 2026-12-18

## 1. Verdict & Scope

Tier 2 simulated Assist and shopping with serving and concurrent companion probes. The historical comparison is the QEngine 2.4.0 MTP run from December 17. QEngine remains the production baseline. Nano passes 145/156 Assist rows, with 8.17 s p90 versus 0.84 s on QEngine.

## 2. Tested Stacks

Both runs use the two RTX 3090s over PCIe with resident ASR, TTS and embedding. Nano uses llama.cpp 3ea58b1, MXFP4, layer split with CPU expert placement, one 16K slot and no MTP. The fixtures and seeds match the QEngine run. Nano uses Low Reasoning with a 128-token reasoning budget for quality. The serving corpus preserves the fixture generator, with model-native token counts. The 16K profile supports 4K, 8K and 14.5K input buckets with answer space.

## 3. Speed & Context Matrix

| Stage | Valid | TTFT s | Visible TTFT s | Effective prefill tok/s | Client decode tok/s | Engine decode tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cold/none/4096 | 3/3 | 13.744 | 17.232 | 302.83 | 37.12 | 36.78 |
| cold/low/4096 | 3/3 | 13.678 | 15.055 | 304.29 | 36.2 | 35.54 |
| cold/none/8192 | 3/3 | 26.777 | 30.319 | 308.36 | 36.65 | 36.39 |
| cold/low/8192 | 3/3 | 26.73 | 27.963 | 308.9 | 36.71 | 35.89 |
| cold/none/14500 | 3/3 | 46.505 | 49.927 | 313.02 | 35.75 | 35.53 |
| cold/low/14500 | 3/3 | 46.077 | 47.103 | 315.93 | 37.13 | 36.11 |
| warm/none/14500 | 3/3 | 0.145 | 3.554 | 100265.05 | 36.95 | 36.64 |
| warm/low/14500 | 3/3 | 0.145 | 1.181 | 100354.39 | 37.44 | 36.42 |
| decode/none/4096 | 3/3 | 13.8 | 17.312 | 304.28 | 36.07 | 36.02 |
| decode/low/4096 | 3/3 | 13.771 | 17.298 | 304.91 | 35.66 | 35.58 |
| needle_concurrent/low/14500 | 1/1 | 46.098 | 47.545 | 315.65 | 35.78 | 35.31 |

At 4K Low, cold TTFT is 13.678 s versus 0.74 s on QEngine. Sustained client decode is 35.66 versus 218.48 tok/s, and the 512-token probe takes 28.10 versus 3.12 s end to end.

## 4. Quality & Agent Reliability

| Metric | QEngine 2.4 | Nano MXFP4 |
| --- | ---: | ---: |
| Assist passes | 148 | 145 |
| Unrequested actions | 1 | 1 |
| Assist p90, seconds | 0.84 | 8.17 |
| Shopping rules | 0.9841 | 1.0 |
| General shopping accuracy | 0.9333 | 0.9167 |
| Missing shopping assignments | 0 | 0 |

One Nano row (d02, repeat 1) changed six unrequested synthetic lights. All 156 Assist runs and 33 shopping requests terminated with stop.

## 5. Resources, Coexistence & Limits

The full serving rows include finish reasons and cache proof. The none label denotes the requested effort. Nano emitted reasoning in 15 of the none requests. The shorter profile omits 64K and 118K. For the near-capacity concurrent probe and GPU minima see summary.json. The candidate event log contained 0 non-fixture request IDs through the timed stages. The 14,551-token concurrent probe returned the exact needle with voice and embedding activity overlapping. Free VRAM minima were 2,832 and 2,668 MiB. Both cards throttled thermally. Candidate and reference measurements ran on different days.

## 6. Restoration & Cleanup

Production QEngine and voice companions were restored and exercised. The prior Nano smoke verified vision and a valid automatic tool round trip on the candidate direct route. Through the temporary gateway, Responses, Low Reasoning, tool roundtrip and vision passed. The none smoke still emitted reasoning. The benchmark uses LlamaSwap for candidate measurements. The candidate gateway smoke uses a temporary loopback proxy on the production LiteLLM image. The production home-hermes check runs after restoration.
