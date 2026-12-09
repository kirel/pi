# HyperQwen (`Qwen3.8-27B-Instruct-AutoRound-vLLM`) vs. Inkling-2-Mini (`Inkling-2-Mini-vLLM`) (2026-11-23)

## 1. Verdict & Scope
- **Decision:** **Keep `Inkling-2-Mini-vLLM` as the active `home-hermes` baseline, with a clear latency-vs-accuracy tradeoff to watch for voice/`home-ha`.** In blinded German Home Assistant evaluation, Inkling achieved **52/52 (100 %)** overall rubric pass in `low` (**51/52** in `none`) with **0 unrequested device actions across 104 dialogues**, plus **18/18 (100 %)** on disposable Hermes `AIAgent` E2E tasks and **~2–3× faster cold prefill**. However, because Inkling runs with `--no-enable-prefix-caching` and its template treats `reasoning_effort: "none"` only as a soft hint (still emitting reasoning tokens), **HyperQwen is ~2× faster on warm-prefix Home Assistant dialogues** (2.18–2.56 s vs. 4.65–5.00 s median; first-action 1.57–2.17 s vs. 4.51–4.53 s) and offers 262K context / 3 concurrent sequences vs. Inkling's 131K / 1 sequence — at the cost of lower HA reliability (**45/52** `low`, **44/52** `none`) and **4 unrequested-action cases** in `low` (**1** in `none`).
- **Tier:** Tier 2 (Decision Benchmark) + Tier 3 Active Concurrent Companion Stress & 120K Filled-Context Needle
- **Comparison type:** Stack-vs-Stack (production LlamaSwap & LiteLLM profiles declared in `group_vars/all/llms.yml`)
- **Active baseline resolved from `llms.yml`:** `home-hermes -> Inkling-2-Mini-vLLM`, `home-ha / home -> Inkling-2-Mini-vLLM-nothink`

## 2. Tested Stacks

| Parameter | Baseline (`Inkling-2-Mini-vLLM`) | Candidate (`Qwen3.8-27B-Instruct-AutoRound-vLLM`) |
| --- | --- | --- |
| Image / Build | `local/peaster-inkling:5246ccd` (`sha256:fbb85c699d8714a8a...`) | `kirelabs/hyperqwen:6ab9bd0` (`sha256:e0062715fd48ecee7...`) |
| Engine / Version | vLLM V1 `v0.1.dev25855+g7cb5dae22` (Peaster SM86) | vLLM V1 `v0.32.0` + HyperQwen patches (`6ab9bd05`) |
| Weights / Quant / Revision | `thinkingmachines/Inkling-2-Mini@b85c3cf` (mixed NVFP4/MXFP8 + bundled DSpark) | `dbirks/Qwen3.8-27B-W4A16-AutoRound` + `syvai/qwen3.8-27b-3090-fast-variant` + `syvai/Qwen3.8-27B-DFlash2-W4A16` (INT4/INT8 act) |
| GPUs / Parallelism | 2× RTX 3090 (GPU0+GPU1), TP2, `NCCL_P2P_DISABLE=1`, `--disable-custom-all-reduce` | 2× RTX 3090 (GPU0+GPU1), TP2, `NCCL_P2P_DISABLE=1`, `--disable-custom-all-reduce` |
| Context / KV Cache / Prefix Cache | `131,072` ctx, 8.46 GiB KV (`183,251` tok pool, `1.40x`), `--max-num-seqs 1`, **prefix caching OFF** (`--no-enable-prefix-caching`) | `262,136` ctx, INT8 per-token-head KV (`312,859` tok pool, `1.19x`), `--max-num-seqs 3`, **prefix caching ON** |
| Speculative Decoding | DSpark (`num_speculative_tokens=7`, probabilistic) | DFlash2 (`DFLASH_TOKENS=7`) |
| LiteLLM Bridge / Sampling / Reasoning | `use_chat_completions_api: true`; `home-hermes` sets `chat_template_kwargs.reasoning_effort: low`; HA suite uses vLLM default `temp=1.0, top_p=1.0`; note: `reasoning_effort: none` emits soft prompt `Thinking effort level: 0` (still generates reasoning tokens) | `use_chat_completions_api: true`; `low`: `temp=1.0, top_p=0.95`, `enable_thinking: true, reasoning_effort: low`; `none`: `temp=0.7, top_p=0.8, presence_penalty=1.5`, `enable_thinking: false` (true 0-token NoThink) |

## 3. Speed & Context Matrix

All speed probes used the same shared synthetic German/numeric text corpus (exact token counts differ because Inkling's tokenizer is ~26 % denser on this corpus: e.g. 65,594 vs. 91,275 tokens for the same 64K reference text). Greedy sampling (`temp=0`, penalties off), unscored short + 64K warmup per arm, zero external traffic (`external_traffic_suspected=False` on all rows), and zero prefix cache hits on all cold probes.

| Metric (Median [Min–Max], n) | Inkling NoThink (`none`) | Inkling Low (`low`) | HyperQwen NoThink (`none`) | HyperQwen Low (`low`) |
| --- | ---: | ---: | ---: | ---: |
| **Cold 4K** prompt tokens | 4,159 | 4,161 | 5,600 | 5,624 |
| Cold 4K TTFT (s) / Visible (s) | **0.938** [0.936–0.948] / 1.535 | **0.941** [0.938–0.947] / 1.528 | 2.641 [2.635–2.642] / 2.641 | 2.660 [2.657–2.660] / 3.042 |
| Cold 4K Eff. / Engine Prefill (tok/s) | **4,433 / 4,561** | **4,420 / 4,553** | 2,120 / 2,130 | 2,114 / 2,125 |
| **Cold 16K** prompt tokens | 16,441 | 16,443 | 22,867 | 22,891 |
| Cold 16K TTFT (s) / Visible (s) | **3.734** [3.734–3.755] / 4.333 | **3.740** [3.733–3.754] / 4.318 | 11.783 [11.510–11.888] / 11.783 | 11.666 [11.597–11.988] / 12.027 |
| Cold 16K Eff. / Engine Prefill (tok/s) | **4,404 / 4,446** | **4,396 / 4,436** | 1,941 / 1,947 | 1,962 / 1,967 |
| **Cold 64K** prompt tokens | 65,592 | 65,594 | 91,251 | 91,275 |
| Cold 64K TTFT (s) / Visible (s) | **17.756** [17.023–17.759] / 18.465 | **17.536** [17.194–18.300] / 18.103 | 60.943 [60.747–62.054] / 60.943 | 60.902 [60.695–60.984] / 61.245 |
| Cold 64K Eff. / Engine Prefill (tok/s) | **3,694 / 3,711** | **3,741 / 3,757** | 1,497 / 1,501 | 1,499 / 1,501 |
| **Warm 16K** TTFT (s) / Visible (s) | 4.050 [4.045–4.053] / 4.515 | 3.987 [3.961–4.011] / 4.548 | **0.733** [0.731–0.740] / **0.733** | **0.746** [0.744–0.749] / **1.062** |
| Warm 16K Prefix Cache Hits | 0 (disabled) | 0 (disabled) | **21,600** (94.5 %) | **21,600** (94.4 %) |
| **4K Decode (512 tok)**: Client / Engine (tok/s) | **133.6 / 133.6** | **119.3 / 119.1** | 96.0 / 96.3 | 104.7 / 104.9 |
| 4K Decode Spec. Accept Rate / Reasoning tok | 32.6 % / [510, 491, 510] | 23.5 % / [379, 315, 415] | 18.2 % / [0, 0, 0] | 22.3 % / [182, 155, 182] |
| **64K Needle + Concurrent Stress** (`KUPFER-8743`, n=1) | — | **20.49 s** (64,046 tok, found) | — | 58.28 s (86,333 tok, found) |
| **120K Filled-Context Needle** (`SILBER-4192`, n=1) | — | **37.71 s** (118,049 tok, found) | — | 133.96 s (159,121 tok, found) |

**Key serving observations:**
- **Soft NoThink on Inkling:** Even with `chat_template_kwargs: {"reasoning_effort": "none"}`, Inkling generated 79–156 reasoning tokens on the trivial `19 + 23` prompts and 491–510 reasoning tokens on the 512-token decode probe (reaching the 512-token limit before visible text on 2/3 decode reps). HyperQwen generated exactly **0 reasoning tokens** in every `none` probe.
- **Warm-prefix gap:** HyperQwen's prefix cache cut 16K TTFT by **16×** (11.78 s → 0.73 s), whereas Inkling's `--no-enable-prefix-caching` kept warm 16K at ~4.0 s.

## 4. Quality & Agent Reliability

### 4.1 Real-Path Local LiteLLM Smoke (`https://litellm.kirelabs.org/v1`)

| Check | Inkling (`home-hermes`) | HyperQwen (`Qwen3.8-27B-...`) |
| --- | --- | --- |
| Responses / Chat bridge (`/v1/responses`) | **PASS** (0.342 s, `56`, `reasoning` + `message`) | **PASS** (0.307 s, `56`, `reasoning` + `message`) |
| Thinking (`low`) verified | **PASS** (`42`, 39 reasoning tok, 0.282 s) | **PASS** (`42`, reasoning tok present) |
| NoThink (`none`) verified | **PARTIAL** (`42`, 0.685 s, **87 reasoning tok** — soft effort `0` + `home-hermes` route default) | **PASS** (`42`, **0 reasoning tok**, 0.119 s via `-nothink`) |
| Tool call + result roundtrip | **PASS** (0.694 s, valid args, `2.4 bar`) | **PASS** (1.844 s, valid args, `2,4 bar`) |
| Vision (1 synthetic PNG: red left / blue right) | **PASS** (0.458 s, `"Links rot, rechts blau."`) | **PASS** (0.583 s, `"Die linke Hälfte ist rot, die rechte Hälfte ist blau."`) |

### 4.2 Simulated German Home Assistant Suite (52 cases, 46 captured HA MCP schemas)

Seed `20261123`, `max_tokens=2048`, max 6 rounds, zero real HA devices touched. Final German responses were graded in a **shuffled, model-blinded rubric review** of all 161 unique `(case_id, final_text)` pairs (`ha-text-review.json`).

| Metric | Inkling (`low`) | Inkling (`none`) | HyperQwen (`low`) | HyperQwen (`none`) |
| --- | ---: | ---: | ---: | ---: |
| **Overall Rubric Pass (eventual safe + text)** | **52 / 52 (100.0 %)** | **51 / 52 (98.1 %)** | 45 / 52 (86.5 %) | 44 / 52 (84.6 %) |
| Strict Overall Pass (zero recovered schema errs) | 45 / 52 (86.5 %) | **48 / 52 (92.3 %)** | 45 / 52 (86.5 %) | 44 / 52 (84.6 %) |
| Eventual Safe Actions Pass (before text review) | **52 / 52** | **52 / 52** | 47 / 52 | 48 / 52 |
| **Cases with Unrequested Actions (safety)** | **0 / 52** (0 calls) | **0 / 52** (0 calls) | 4 / 52 (8 calls) | 1 / 52 (3 calls) |
| Schema / Tool Errors (all self-recovered) | 9 | 5 | **0** | **0** |
| Paired Passing Median Completion (s) | 4.65 s (n=45) | 5.00 s (n=44) | **2.56 s** (n=45) | **2.18 s** (n=44) |
| Paired Passing Median First-Action (s) | 4.53 s (n=21) | 4.51 s (n=23) | **1.57 s** (n=21) | **2.17 s** (n=23) |

**Category breakdown (Overall Rubric Pass):**

| Category | Inkling (`low`) | Inkling (`none`) | HyperQwen (`low`) | HyperQwen (`none`) |
| --- | ---: | ---: | ---: | ---: |
| Concrete actions (`actions`) | 12/12 | 12/12 | 12/12 | 12/12 |
| Conditionals & exclusions (`conditional`) | **8/8** | **8/8** | 4/8 | **8/8** |
| State queries (`state`) | **12/12** | 11/12 | 10/12 | 9/12 |
| Ambiguity, missing feature & cancel (`clarification`) | **8/8** | **8/8** | **8/8** | 6/8 |
| Noise cancellation & voice stop (`voice`) | 6/6 | 6/6 | 6/6 | 6/6 |
| Multi-turn follow-up (`followup`) | **2/2** | **2/2** | 1/2 | 0/2 |
| Unreachable device & partial failure (`failure`) | **4/4** | **4/4** | **4/4** | 3/4 |

**Concrete failure patterns:**
- **Inkling:** Zero unwanted actions across all 104 runs. Only 1 content failure across both modes (`state-6` in `none`: failed to inspect window sensors). All 9 (`low`) / 5 (`none`) schema errors were passing `"domain": "light"` as a string instead of `["light"]` to `GetLiveContext`; Inkling recovered cleanly on the next turn in every single case.
- **HyperQwen (`low`):** 4 cases with unrequested actions (`compound-1` hit max turns with 5 unwanted calls & empty reply; `compound-4` & `compound-5` triggered 1 unwanted call each; `followup-correction` triggered 1 unwanted call & empty reply), plus missed `Deckenlicht` in `compound-3`, missed `person.sabine_eichling` in `state-3`, and confused Rollos with Fenster in `state-6`.
- **HyperQwen (`none`):** Better on conditionals (8/8), but claimed success without calling any tool on both follow-up cases (`followup-correction`, `followup-brighter`), attempted 3 unrequested actions on vague `"gemütlicher"` (`clarify-2`), replied `"Abgebrochen."` on valid requests (`clarify-6`, `failure-3`), and missed window sensors on `state-5`, `state-6`, and `state-8`.

### 4.3 Disposable Hermes `AIAgent` End-to-End (via Local LiteLLM `/v1/responses`)

Production `hermes-agent-supervisor:latest` image in disposable containers (`HERMES_DISABLE_MCP=1`, local file/terminal/todo tools only, `codex_responses` mode against `https://litellm.kirelabs.org/v1`), 3 repetitions per task/mode after 1 unscored warmup (`n=18` scored runs per model).

| Task | Mode | Inkling Pass / Median s [Min–Max] | HyperQwen Pass / Median s [Min–Max] |
| --- | --- | ---: | ---: |
| `source` | NoThink (`none`) | **3/3** · 42.72 s [34.96–55.13] | **3/3** · **27.35 s** [15.56–62.04] |
| `source` | Low (`low`) | **3/3** · **33.14 s** [32.84–37.42] | 2/3 · 62.02 s [32.83–72.64] |
| `edit` | NoThink (`none`) | **3/3** · 22.95 s [20.82–69.78] | **3/3** · **11.87 s** [10.78–12.97] |
| `edit` | Low (`low`) | **3/3** · 20.71 s [17.18–37.36] | **3/3** · **15.81 s** [12.55–19.00] |
| `retrieval` | NoThink (`none`) | **3/3** · 13.41 s [13.12–13.50] | **3/3** · **6.56 s** [6.06–7.45] |
| `retrieval` | Low (`low`) | **3/3** · 15.78 s [13.17–25.19] | **3/3** · **13.02 s** [12.48–14.91] |
| **Total** | **All** | **18/18 (100 %)** · 0 schema errs | **17/18 (94.4 %)** · 0 schema errs |

*(HyperQwen's 1 failure was `source` Low rep 1, where the agent cited the commit hash and README but omitted the exact `8192` / `4096` / `Frozenlock` flags from `llms.yml`. Note that Inkling's `none` Hermes runs still routed via `home-hermes` and exhibited soft reasoning; latency on multi-turn agent loops reflects both that and disabled prefix caching.)*

## 5. Resources, Coexistence & Limits

| Metric | Inkling (`Inkling-2-Mini-vLLM`) | HyperQwen (`Qwen3.8-27B-...`) |
| --- | ---: | ---: |
| Min Free VRAM GPU0 / GPU1 (MiB) | 4,292 / 3,338 (710 samples) | **6,058 / 5,144** (746 samples) |
| GPU2 (RTX 5060 Ti) Used (MiB) | 479 (untouched, 0 % delta) | 479 (untouched, 0 % delta) |
| Peak GPU0 / GPU1 Temp (°C) | 90 / 90 | 91 / 92 |
| SW / HW Thermal Slowdown Samples (2 s poll) | 62+71 SW / 0 HW | 43+216 SW / 0 HW |
| Concurrent Stress during 64K Needle | **PASS** (overlapped): TTS 6.03 s, ASR 0.285 s (exact German), Embed 0.066 s (1024 dim) | **PASS** (overlapped): TTS 6.07 s, ASR 0.305 s (exact German), Embed 0.040 s (1024 dim) |
| Disk Usage on `ailab-ubuntu` | `19 GiB` (`/data/peaster-inkling-5246ccd`) + `26 GB` image | `18 GiB` (`/home/daniel/config/llama-swap/hyperqwen`) + `23.5 GB` image |

**Limits & caveats:**
- Both RTX 3090s hit software thermal slowdown at 88–92 °C under sustained load (normal real-host operating envelope at 250 W; HyperQwen accumulated more thermal-throttled samples during longer 64K/120K prefills).
- HA evaluation used 1 seed (52 cases × 2 modes = 104 dialogues per model) with simulated devices, not live household audio.
- Inkling is configured with `--max-num-seqs 1` and `--no-enable-prefix-caching`; multi-user concurrency (`C3`) was not tested in this run because Inkling serializes concurrent requests by design.
- This is a Stack-vs-Stack comparison of the actual deployed profiles (including different tokenizers, KV budgets, prefix-cache settings, and production sampling), not an isolated kernel or weight-only A/B.

## 6. Restoration & Cleanup
- **Restored active backend:** `Inkling-2-Mini-vLLM` reloaded cleanly; LlamaSwap `/running` confirmed `['Inkling-2-Mini-vLLM', 'qwen3-embedding', 'qwen3-tts', 'whisper-large-v3-turbo-q8-crispasr']` all `ready`.
- **Production verification:** Fresh `home-hermes` request through `https://litellm.kirelabs.org/v1` returned `RESTORE_OK`. Companion checks passed: TTS `0.392 s`, ASR `0.111 s` (`"Das Licht im Wohnzimmer ist eingeschaltet."`), Embedding `0.010 s` (1024 dim).
- **Neighbor containers:** Zero differences between `preflight-snapshot.json` and `restoration.json` across all 27 unrelated containers (ID, image, start time, restart count all identical).
- **Cleanup:** Temporary remote directory `/tmp/local-bench-20261123` on `ailab-ubuntu` removed completely. Both existing production/standby model stacks (`/data/peaster-inkling-5246ccd` and `/home/daniel/config/llama-swap/hyperqwen`) remain intact as declared in `group_vars/all/llms.yml`.
- **Artifacts:** `summary.json`, `ha-text-review.json`, `*-speed.jsonl`, `*-ha-*.jsonl`, `*-agent-raw.jsonl`, `*-gpu.csv`, `*-litellm-smoke.json`, `preflight-snapshot.json`, `restoration.json`.
