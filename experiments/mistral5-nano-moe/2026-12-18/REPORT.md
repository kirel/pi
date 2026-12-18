# Nano MXFP4 with automatic expert cache · 2026-12-18

## 1. Verdict & Scope

Quality follow-up to the flag screening plus a targeted document reuse experiment. Keep QEngine for interactive use. For repeated questions about one document, preloading a stable prefix with the original large batches gave the lowest total time in this single trial. No overnight endurance or general reasoning qualification.

## 2. Tested Stacks

Same image and weights as the flag screening. Isolated loopback, two 3090s, one 16K slot, CPU projector, --moe-cache-fit, resident embedding, ASR and TTS. The initial and resumed workers both selected 8192 batch and microbatch with 21250 MiB expert cache. The small variant used 512 for both, --checkpoint-min-step 256 and 27216 MiB expert cache. This changes several parameters together. Historical Nano and QEngine 2.4 used LlamaSwap. See manifest.json and the suite manifests for exact settings.

## 3. Speed & Context Matrix

One pass per variant through the prior Nano corpus needle_64k field (actually 14.5K tokens). Each question replaces the previous suffix, with no assistant history. Same system instruction and salt within each group. Low with 128 reasoning tokens. All 12 answers exactly KUPFER-8743. Each total includes all four calls and any priming cost.

| Configuration | First call elapsed s | Median subsequent TTFT s | Reused tokens on follow-ups | Total s |
|---|---:|---:|---:|---:|
| Initial 8192 | 20.10 | 9.88 | 6354 | 55.53 |
| Small 512 | 122.32 | 3.98 | 14034 | 138.54 |
| Winner 8192 with prime | 5.48 after 19.83 prime | 2.20 | 14481 | 37.73 |

Prime used the same system message and user corpus text minus the final 128 characters with max_tokens 1. All questions included the entire text. This puts a checkpoint just inside the common prefix. Exact boundaries depend on tokenization. See probe.jsonl in each directory and winner/prime.json. No explicit document priming in the quality suites.

## 4. Quality & Agent Reliability

Verified matching harness and fixture hashes, seeds and repeats. HA seed increments per repeat. Shopping seed controls item order. The first 14 HA results were retained verbatim after pausing for checkpoint tests. A partially processed next case was discarded. After a fresh warmup the original harness resumed at case 15 using the same settings. The restart can affect latency. The separate six-case small smoke is excluded.

| Profile | HA pass | HA p50 / p90 s | Unrequested rows | Shopping rules | General | Shopping p50 s |
|---|---:|---:|---:|---:|---:|---:|
| QEngine 2.4 | 148/156 | 0.415 / 0.84 | 1 | 62/63 | 56/60 | 0.21 |
| Previous Nano | 145/156 | 5.62 / 8.17 | 1 | 63/63 | 55/60 | 6.97 |
| Nano MoE cache | 146/156 | 6.655 / 15.83 | 1 | 63/63 | 56/60 | 9.52 |

All 156 HA rows and 33 shopping requests ended with stop. No missing assignments. d02 changed six extra synthetic lights. In repeat one, 20 rows processed over 8000 uncached tokens. Neither later repeat had such a row. See summary.json for category, argument and reply scores. No real actions.

## 5. Resources, Coexistence & Limits

The resumed worker peaked at 90/92 C with thermal slowdown on both cards. Across the two large-batch sessions GPU free space fell to 2094/2722 MiB. The resumed worker alone reported 3138670.98 MiB of direct reads over its lifetime including warmups, document probe and quality work. These are engine counters, not physical disk telemetry or writes. Sequential runs had different thermal starting points. Voice remained loaded, without concurrent stress testing.

## 6. Restoration & Cleanup

All three restore.json files confirm home-hermes, TTS, ASR, 1024-dimensional embeddings and four ready services. Temporary workers removed. Aliases unchanged. Reused the weights, no downloads. Diagnostics retained under /data/nemochonk-5b23cec in quality-D-18, cp-18 and resume-D-18.
