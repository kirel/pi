# Nano MXFP4 flag screening, 2026-12-18

## 1. Verdict & Scope

Tier 1 subset, sustained Low decode only. D reduced median elapsed time by 30.5% and raised client decode by 19.2% against the previous Nano run. No alias change. This comparison does not establish HA latency or quality.

## 2. Tested Stacks

A reuses decode/low rows from mistral5-nano-mxfp4-llamacpp-20261218 via LlamaSwap. B–F ran sequentially on a temporary loopback llama-server with the same image and weights, 34 GiB container RAM limit, two 3090s, one 16K slot, resident embedding, ASR and TTS. All five use --no-mmproj-offload. C through F each add one independent change to B. See manifest.json for arguments and hashes.

## 3. Speed & Context Matrix

Medians of three runs. Same benchmark_local_model.stream_chat with 128 reasoning tokens and run_speed_stage decode instruction, fresh timestamp salts, one unscored warmup per worker. All 15 rows generated 512 tokens with length termination and zero cached tokens. TTFT includes reasoning. Visible measures first text. Rates in tokens/s, times in seconds.

| Arm | Engine prefill | TTFT | Visible | Client decode | Engine decode | Total |
|---|---:|---:|---:|---:|---:|---:|
| A Previous | 306.65 | 13.77 | 17.30 | 35.66 | 35.58 | 28.10 |
| B CPU projector | 354.73 | 11.92 | 15.16 | 39.82 | 39.72 | 24.75 |
| C Load none | 403.96 | 10.48 | 14.30 | 36.31 | 36.23 | 24.56 |
| D MoE cache fit | 567.78 | 7.50 | 11.20 | 42.50 | 42.30 | 19.52 |
| E MTP 2 | 327.49 | 13.00 | 17.57 | 23.72 | 23.64 | 34.43 |
| F MTP 3 | 326.77 | 13.04 | 18.30 | 20.40 | 20.33 | 37.95 |

## 4. Quality & Agent Reliability

No HA, shopping, tools, gateway candidate or vision retest. MTP median draft acceptance was 40.3% for E and 29.0% for F. No combined MTP and expert cache run.

## 5. Resources, Coexistence & Limits

D selected all CPU experts, 21250 MiB GPU expert cache, CPU share zero, batch and microbatch 8192, six threads and automatic load mode. This measures the whole preset. Direct reads totaled 141120.58 MiB across the worker lifetime. Small batch hit rate was 96.16%. KV and indexer buffers totaled 160 MiB. D reached 89 C on both GPUs with thermal slowdown and minima of 2304/2836 MiB free. B and C fell below target on GPU1. See summary.json for per-arm minima and throttle samples. The sequence was not randomized. Thermal drift, disk caching and transport differences limit attribution. Voice services remained resident without deliberate concurrent stress.

## 6. Restoration & Cleanup

QEngine unloaded only after an empty router snapshot. Temporary containers removed on exit. Existing weights reused, no new model downloads. Production home-hermes returned the expected answer via LiteLLM, TTS produced audio, ASR returned text and embedding dimension was 1024. All four services ready in restore.json. Host diagnostics retained under /data/nemochonk-5b23cec/flags-18.
