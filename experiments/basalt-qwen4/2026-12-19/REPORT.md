# Qwen4 on one RTX 5060 Ti · HA Assist v0.2

## 1. Verdict & Scope

Targeted Tier 2 HA component only, with an explicit one-run GPU2 exception.
Keep QEngine for latency. Basalt works alongside production on the separate card.
No live HA actions, gateway test, full serving matrix or production qualification.

## 2. Tested Stacks

Basalt v0.9.0 Linux x64, jesdga/Qwen4-35B-A3B-Basalt NVFP4
(SHA256 09bc931b1a7b8e2544fcc2b9d8c567f72e778fd4b4cbad0d7c21f7a74e3d07c0).
Single visible RTX 5060 Ti, loopback Chat API, INT8 KV, 16384 context,
768 MiB checkpoint pool, 4608 MiB RAM and 1100 MiB VRAM reserve settings.
[QEngine reference](../../ha-assist-v02/2026-12-19/REPORT.md) on two 3090s.
Identical harness, fixtures, Low request, temperature 0.3, top-k 20,
top-p 0.95 and seeds 20261209–11. One probe and one warmup excluded.

## 3. Speed & Context Matrix

Warm task latency median/p90 0.84/1.28 s versus 0.475/0.85 s.
First probe including startup took 13 s. Engine reported 10761 uncached
tokens at 4938 tokens/s, TTFT 2.3 s. Single observation, no SSE measurement.

## 4. Quality & Agent Reliability

337/360 versus 344/360. Paired bootstrap over 120 cases keeping repeats
together (Python random.choices, seed 19, 10000 samples, sorted indices
250 and 9750) gives −6.1 to +1.9 percentage points for the 95% interval.
Eight rows with unrequested actions versus seven. Eight with wrong arguments
versus zero, including all repeats of a03 and mx02. Zero request errors.

## 5. Resources, Coexistence & Limits

Engine placement 11.5 GiB GPU and 11.4 GiB RAM. Two-second GPU samples
show at least 1037 MiB free, maximum 58 °C and no hardware thermal slowdown.
Existing desktop and media containers stayed up. No simultaneous generation
stress test. Differences cover the whole stack including quantization.

## 6. Restoration & Cleanup

Basalt exited. GPU2 returned to 14164 MiB free. QEngine, embedding, ASR and
TTS remained ready in LlamaSwap. No alias changes or restarts. Download parts
removed. Model and runtime retained on AI Lab under /data/basalt-1219 (33 GiB).
