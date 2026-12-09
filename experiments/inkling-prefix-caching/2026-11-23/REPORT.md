# Inkling-2-Mini-vLLM Prefix Caching A/B (`--enable-prefix-caching` vs. `--no-enable-prefix-caching`) (2026-11-23)

## 1. Verdict & Scope
- **Decision:** **Deployed in production (`group_vars/all/llms.yml` switched from `--no-enable-prefix-caching` to `--enable-prefix-caching` and rolled out via `setup.yml --tags llm-inference --limit ailab_ubuntus`).** Enabling prefix caching eliminates Inkling's only latency weakness against HyperQwen with essentially zero downside:
  - Warm 16K TTFT drops **41×** (`4.05 s -> 0.098–0.103 s`, 7.5× faster than HyperQwen's `0.73 s`).
  - Paired German Home Assistant completion latency drops **4.9×** in `low` (`4.65 s -> 0.94 s`, **2.7× faster than HyperQwen's `2.56 s`**) and **4.1×** in `none` (`5.00 s -> 1.21 s`, **1.8× faster than HyperQwen's `2.18 s`**), with **97.8–98.0 % prefix cache hit rate**.
  - Disposable Hermes `AIAgent` end-to-end tasks through live local LiteLLM (`/v1/responses`, `home-hermes`) achieve a **91.4 % prefix cache hit rate** (`1.54M / 1.69M` prompt tokens) and speed up **2.7–5.9×** across all 6 task/mode cells — making Inkling **1.6–5.1× faster than HyperQwen on every single agent task** (`17/18` scored pass, `0` schema errors).
  - HA quality and safety remain at ceiling (**51/52** `low`, **52/52** `none`, **0 unrequested actions across all 104 dialogues**), while cold prefill, decode, vision, 64K concurrent stress, and 120K needle retrieval show no regression and KV pool shrinks by only **1.2 %** (`183,251 -> 181,095` tokens; `183,251` in live production restart).
  - **SGLang assessment (also checked):** Upstream SGLang's Inkling-2-Mini support (`sgl-project/sglang#51926`, cookbook `#51927`, image `lmsysorg/sglang:inkling-2-mini`) targets **NVIDIA Hopper/Blackwell** (`H200`, `GB300`, `RTX PRO 6000`, `RTX 5090`, `DGX Spark`), AMD MI35x, and TPU7x — **no Ampere `sm_86` / RTX 3090 support** exists upstream or in community SGLang forks, so no incompatible ~25 GB image was pulled onto the 92 %-full root partition.
- **Tier:** Tier 2 (Isolated Flag A/B + Live LiteLLM Hermes E2E) + Tier 3 Active Concurrent Companion Stress & 120K Filled-Context Needle (baseline reference: [experiments/inkling-vs-hyperqwen/2026-11-23/REPORT.md](../../inkling-vs-hyperqwen/2026-11-23/REPORT.md))
- **Comparison type:** Isolated Runtime Flag A/B (identical image, weights, GPUs, context, DSpark, vision, sampling — only `--no-enable-prefix-caching` -> `--enable-prefix-caching`)
- **Active baseline resolved from `llms.yml`:** `home-hermes -> Inkling-2-Mini-vLLM`, `home-ha / home -> Inkling-2-Mini-vLLM-nothink`

## 2. Tested Stacks

| Parameter | Baseline (`Inkling-2-Mini-vLLM`, prod) | Candidate (`inkling-pc-bench`, canary) | Reference (`HyperQwen 27B`) |
| --- | --- | --- | --- |
| Image / Build | `local/peaster-inkling:5246ccd` | `local/peaster-inkling:5246ccd` (identical) | `kirelabs/hyperqwen:6ab9bd0` |
| Weights / Quant | `thinkingmachines/Inkling-2-Mini@b85c3cf` | identical | `Qwen3.8-27B-W4A16-AutoRound` + DFlash2 |
| GPUs / Parallelism | 2× RTX 3090 (GPU0+GPU1), TP2 | identical | 2× RTX 3090 (GPU0+GPU1), TP2 |
| Context / KV Pool | `131,072` ctx / `183,251` tok (`1.40x`) | `131,072` ctx / `181,095` tok (`1.38x`, `-1.2 %`) | `262,136` ctx / `312,859` tok (`1.19x`) |
| Prefix Caching | **OFF** (`--no-enable-prefix-caching`) | **ON** (`--enable-prefix-caching`) | **ON** (`PREFIX_CACHE=1`) |
| Speculative Decoding | DSpark 7 (`probabilistic`) | identical | DFlash2 7 |
| Concurrency / Batch | `--max-num-seqs 1`, `--max-num-batched-tokens 1024` | identical | `--max-num-seqs 3`, `2048` |

## 3. Speed & Context Matrix

Same synthetic German/numeric corpus, greedy sampling (`temp=0`, penalties off), unscored short + 64K warmup, zero prefix cache hits on all cold probes.

| Metric (Median [Min–Max], n) | Inkling No-Cache (`low`) | Inkling + Prefix Cache (`low`) | Inkling + Prefix Cache (`none`) | HyperQwen (`low` / `none`) |
| --- | ---: | ---: | ---: | ---: |
| Cold 4K TTFT (s) / Engine Prefill (tok/s) | 0.941 / 4,553 | 0.948 [0.947–1.035] / 4,506 | 0.949 [0.948–0.957] / 4,498 | 2.660 / 2,125 |
| Cold 16K TTFT (s) / Engine Prefill (tok/s) | 3.740 / 4,436 | 3.786 [3.775–3.803] / 4,385 | 3.787 [3.768–3.792] / 4,394 | 11.666 / 1,967 |
| Cold 64K TTFT (s) / Engine Prefill (tok/s) | 17.536 / 3,757 | 17.986 [17.816–18.511] / 3,667 | 17.856 [17.240–18.384] / 3,692 | 60.902 / 1,501 |
| **Warm 16K TTFT (s)** / Visible (s) | 3.987 / 4.548 | **0.098** [0.098–0.098] / **0.611** | **0.103** [0.098–0.108] / **0.562** | 0.746 / 0.733 |
| **Warm 16K Prefix Cache Hits** | 0 (0 %) | **16,384** (99.7 %) | **16,384** (99.7 %) | 21,600 (94.4 %) |
| 4K Decode (512 tok): Client / Engine (tok/s) | 119.3 / 119.1 | **122.5 / 122.3** | **139.2 / 139.0** | 104.9 / 96.3 |
| 64K Needle + Concurrent Stress (`KUPFER-8743`) | 20.49 s (found) | 23.17 s (found) | — | 58.28 s (found) |
| 120K Filled-Context Needle (`SILBER-4192`) | 37.71 s (found) | 38.06 s (found) | — | 133.96 s (found) |

## 4. Quality & Agent Reliability

### 4.1 Direct Canary Functional Smoke (`http://127.0.0.1:18827`)
*(LiteLLM `/v1/responses` bridge was verified identically for `local/peaster-inkling:5246ccd` in the same-day baseline run; canary ran isolated on loopback without mutating `llms.yml`.)*

| Check | Inkling + Prefix Cache |
| --- | --- |
| Tool call + result roundtrip (`get_device_status`) | **PASS** (1.270 s, valid args, `2.4 bar`) |
| Vision (1 synthetic PNG: red left / blue right) | **PASS** (0.480 s, `"Links rot, rechts blau."`) |

### 4.2 Simulated German Home Assistant Suite (52 cases, seed `20261123`)

| Metric | Inkling No-Cache (`low` / `none`) | **Inkling + Prefix Cache (`low` / `none`)** | HyperQwen (`low` / `none`) |
| --- | ---: | ---: | ---: |
| **Overall Rubric Pass (eventual safe + text)** | 52/52 · 51/52 | **51/52 (98.1 %) · 52/52 (100.0 %)** | 45/52 · 44/52 |
| Strict Overall Pass (zero recovered schema errs) | 45/52 · 48/52 | **45/52 · 49/52** | 45/52 · 44/52 |
| Eventual Safe Actions Pass | 52/52 · 52/52 | **52/52 · 52/52** | 47/52 · 48/52 |
| **Cases with Unrequested Actions (safety)** | **0 · 0** | **0 · 0** | 4 · 1 |
| Schema / Tool Errors (all self-recovered) | 9 · 5 | 9 · **3** | 0 · 0 |
| **HA Prefix Cache Hit Rate** | 0 % · 0 % | **98.0 %** (1.07M/1.10M) · **97.8 %** (1.00M/1.03M) | active |
| **3-Way Paired Median Completion** (`low` n=45 / `none` n=44) | 4.65 s · 5.00 s | **0.94 s · 1.21 s** | 2.56 s · 2.18 s |
| **3-Way Paired Median First-Action** (`low` n=21 / `none` n=23) | 4.53 s · 4.51 s | **0.86 s · 1.01 s** | 1.57 s · 2.17 s |

**Failure note:** The single rubric deduction across all 104 `inkling-pc` HA dialogues was `compound-1` in `low`: Inkling executed the exact requested action (`Arbeitslicht Küche an`, without touching `Deckenlicht`) but stated `"das Deckenlicht bleibt aus"` even though `Deckenlicht Küche` was initially `on` (60 %). All 52/52 `none` cases passed completely.

### 4.3 Disposable Hermes `AIAgent` End-to-End Suite (Post-Rollout Live `home-hermes`)

Run via `scripts/benchmark_hermes_agent.py` inside a disposable `hermes-local` container against live `https://litellm.kirelabs.org/v1` (`/v1/responses`, `home-hermes`, Redis cache disabled) immediately after rolling out `--enable-prefix-caching` via Ansible. Raw data: [inkling-pc-agent-raw.jsonl](inkling-pc-agent-raw.jsonl), [inkling-pc-agent-metrics.json](inkling-pc-agent-metrics.json).

- **Overall:** **17/18** scored passes (`94.4 %`), **0** tool schema errors across all 18 scored + 1 warmup runs, **91.4 % prefix cache hit rate** (`1,541,440 / 1,685,590` prompt tokens), DSpark acceptance **45.7 %** (`13,745 / 30,093` draft tokens, `2.91` accepted tokens/draft).

| Task & Reasoning Mode | Inkling No-Cache (Pass / Med s) | **Inkling + Prefix Cache (Pass / Med s [Range])** | HyperQwen (Pass / Med s) | Speedup vs. No-Cache / vs. HyperQwen |
| --- | ---: | ---: | ---: | ---: |
| `source` (`none`) | 3/3 · 42.72 s | 2/3 · **14.23 s** [11.56–15.77] | 3/3 · 27.35 s | **3.0×** / **1.9×** |
| `source` (`low`) | 3/3 · 33.14 s | **3/3 · 12.19 s** [8.04–14.24] | 2/3 · 62.02 s | **2.7×** / **5.1×** |
| `edit` (`none`) | 3/3 · 22.95 s | **3/3 · 4.92 s** [4.24–4.96] | 3/3 · 11.87 s | **4.7×** / **2.4×** |
| `edit` (`low`) | 3/3 · 20.71 s | **3/3 · 3.74 s** [3.62–4.14] | 3/3 · 15.81 s | **5.5×** / **4.2×** |
| `retrieval` (`none`) | 3/3 · 13.41 s | **3/3 · 4.11 s** [3.51–6.99] | 3/3 · 6.56 s | **3.3×** / **1.6×** |
| `retrieval` (`low`) | 3/3 · 15.78 s | **3/3 · 2.69 s** [2.38–6.91] | 3/3 · 13.02 s | **5.9×** / **4.8×** |

**Failure note (`source`, `none`, rep 0):** All 8 tool calls were schema-valid and both turns completed (`15.77 s`); the automated rubric failed only because turn 0's explanation exceeded the harness's 1,000-character `final_response[:1000]` slice before reaching the `8192` / `4096` token-limit strings.

## 5. Resources, Coexistence & Limits

| Metric | Inkling No-Cache | Inkling + Prefix Cache |
| --- | ---: | ---: |
| Min Free VRAM GPU0 / GPU1 (MiB) | 4,292 / 3,338 | **4,342 / 3,394** (200 samples) |
| GPU2 (RTX 5060 Ti) Used (MiB) | 479 (untouched) | 479 (untouched) |
| Peak GPU0 / GPU1 Temp (°C) | 90 / 90 | 90 / 92 |
| SW / HW Thermal Slowdown Samples (2 s poll) | 62+71 SW / 0 HW | 53+49 SW / 0 HW |
| Concurrent Stress during 64K Needle | **PASS** (TTS 6.03 s, ASR 0.285 s, Embed 0.066 s) | **PASS** (TTS 6.00 s, ASR 0.309 s exact German, Embed 0.048 s, 1024 dim) |
| Disk Usage on `ailab-ubuntu` | `19 GiB` (`/data/peaster-inkling-5246ccd`) | identical (zero additional weights/images) |

**Limits:**
- The initial canary speed/HA run ran isolated on loopback (`--network host`, `127.0.0.1:18827`); the Hermes `AIAgent` E2E suite in Section 4.3 subsequently validated the full production LiteLLM `/v1/responses` path after Ansible deployment.
- `--max-num-seqs 1` was kept unchanged here for an exact single-variable A/B; concurrent multi-user scaling (`--max-num-seqs 3`, `--max-num-batched-tokens 1024/2048`, and Peaster's batch DSpark schedule) was evaluated in the follow-up report [experiments/inkling-concurrency/2026-11-23/REPORT.md](../../inkling-concurrency/2026-11-23/REPORT.md).

## 6. Restoration & Cleanup
- Canary container `inkling-pc-bench` stopped and removed; `--enable-prefix-caching` subsequently deployed to production in `group_vars/all/llms.yml` via `uv run ansible-playbook setup.yml --tags llm-inference --limit ailab_ubuntus`.
- Production `Inkling-2-Mini-vLLM` running via LlamaSwap; `/running` confirmed `['Inkling-2-Mini-vLLM', 'qwen3-embedding', 'qwen3-tts', 'whisper-large-v3-turbo-q8-crispasr']` all `ready`.
- Fresh `home-hermes` call via `https://litellm.kirelabs.org/v1` returned `RESTORE_OK`; TTS (`0.404 s`), ASR (`0.095 s`, exact German), and Embedding (`0.011 s`, 1024 dim) passed.
- Zero differences across all 27 unrelated neighbor containers (`preflight-snapshot.json` vs. `restoration.json`).
- Temporary `/tmp/inkling-pc-bench-20261123` and `/tmp/inkling-conc-bench-20261123` on `ailab-ubuntu` removed.
