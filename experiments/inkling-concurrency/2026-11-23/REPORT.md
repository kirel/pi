# Inkling-2-Mini-vLLM Concurrency & Batch-Size A/B (`--max-num-seqs` / `--max-num-batched-tokens` / Peaster DSpark Batch Schedule) (2026-11-23)

## 1. Verdict & Scope
- **Decision:** **Recommend adopting `--max-num-seqs 3` with `--max-num-batched-tokens 1024` and Peaster's batch-adaptive DSpark schedule (`"num_speculative_tokens_per_batch_size":[[1,1,7],[2,16,3]]`) in `group_vars/all/llms.yml`; do NOT raise `--max-num-batched-tokens` to `2048`.**
  - **C1 parity preserved:** Single-request cold prefill (4K/16K/64K), warm 16K TTFT (`0.108 s` vs `0.109 s`), and sustained 4K decode (`106.4` vs `104.5 tok/s`) stay within noise (`-1.8 %` to `+3.0 %`) because batch size 1 keeps `num_speculative_tokens = 7`.
  - **C3 concurrency doubles throughput and eliminates queuing:** Under 3 parallel warm-16K requests (shared prefix, 128 output tokens each — representative of overlapping Home Assistant + Hermes traffic), wall time drops **2.0×** (`3.49–3.52 s -> 1.77–1.78 s`), aggregate output throughput doubles (`109.2–110.1 -> 210.7–217.2 tok/s`), median TTFT drops **6.4×** (`1.28–1.30 s -> 0.19–0.22 s`), and tail TTFT drops **12×** (`2.37–2.53 s -> 0.19–0.22 s`). Under 3 parallel cold-4K requests (warmed steady state, burst 1), wall time drops **1.54×** (`8.60 s -> 5.57 s`, `89.3 -> 137.8 tok/s`).
  - **Minimal resource cost:** KV cache pool shrinks by only **4.7 %** (`183,251 -> 174,627` tokens, still `1.33x` at 131K), minimum free VRAM on GPU0/GPU1 stays healthy (`4,356 / 3,398 MiB`), and 64K concurrent companion stress, 120K needle retrieval, and vision smoke all pass cleanly.
  - **`--max-num-batched-tokens 2048` rejected:** Both `seq3-b2048` and the fallback `seq2-b2048` failed during vLLM `EngineCore` startup under the `--gpu-memory-utilization 0.80` budget alongside resident embedding/ASR/TTS.
- **Tier:** Tier 2 (Isolated Concurrency/Batch Flag A/B) + Tier 3 Active Concurrent Companion Stress & 120K Filled-Context Needle
- **Comparison type:** Isolated Runtime Flag A/B on identical image/weights (`local/peaster-inkling:5246ccd`, `--enable-prefix-caching`)
- **Active baseline resolved from `llms.yml`:** `home-hermes -> Inkling-2-Mini-vLLM` (`--enable-prefix-caching`, `--max-num-seqs 1`, `--max-num-batched-tokens 1024`, DSpark 7)

## 2. Tested Stacks

| Parameter | Baseline (`seq1-b1024`, live prod) | Candidate 1 (`seq3-b1024`, canary) | Candidate 2 (`seq3-b2048` / `seq2-b2048`) |
| --- | --- | --- | --- |
| Image / Weights | `local/peaster-inkling:5246ccd` / `Inkling-2-Mini@b85c3cf` | identical | identical |
| GPUs / Context | 2× RTX 3090 (GPU0+GPU1), TP2, `131,072` ctx | identical | identical |
| Prefix Caching | **ON** (`--enable-prefix-caching`) | **ON** | **ON** |
| `--max-num-seqs` | `1` | **`3`** | `3` / `2` |
| `--max-num-batched-tokens` | `1024` | `1024` | `2048` |
| DSpark `speculative-config` | `num_speculative_tokens: 7` | `7` + `num_speculative_tokens_per_batch_size: [[1,1,7],[2,16,3]]` | same batch schedule |
| Boot Status / Time | Ready (live) | **PASS** (`119.1 s`) | **FAIL** (both exited during `EngineCore` init) |
| KV Cache Pool (131K concurrency) | `183,251` tok (`1.40x`) | **`174,627` tok (`1.33x`, `-4.7 %`)** | N/A |

## 3. Speed & Context Matrix

Same synthetic German/numeric corpus, greedy sampling (`temp=0`, `reasoning_effort: low`), unscored warmup, zero prefix cache hits on all cold probes.

### 3.1 Single-Stream (`C=1`) Regression Check

| Metric (Median [Min–Max], n=3) | Baseline (`seq1-b1024`) | Candidate (`seq3-b1024`) | Delta |
| --- | ---: | ---: | ---: |
| Cold 4K TTFT (s) / Engine Prefill (tok/s) | 0.958 [0.958–0.958] / 4,466 | 0.969 [0.967–0.970] / 4,415 | +1.1 % |
| Cold 16K TTFT (s) / Engine Prefill (tok/s) | 3.805 [3.804–3.811] / 4,366 | 3.848 [3.844–3.855] / 4,318 | +1.1 % |
| Cold 64K TTFT (s) / Engine Prefill (tok/s) | 17.791 [17.337–18.270] / 3,709 | 18.331 [18.048–18.534] / 3,596 | +3.0 % |
| Warm 16K TTFT (s) / Cache Hits | **0.109** [0.105–0.114] / 16,384 | **0.108** [0.107–0.115] / 16,384 | -0.9 % |
| 4K Decode (512 tok): Client / Engine (tok/s) | 104.5 / 104.4 | **106.4 / 106.3** | +1.8 % |
| 64K Needle + Concurrent Stress (`KUPFER-8743`) | *(20.49–23.17 s prior same-day)* | **20.59 s** (TTFT 18.37 s, found) | Parity |
| 120K Filled-Context Needle (`SILBER-4192`) | *(37.71–38.06 s prior same-day)* | **37.98 s** (TTFT 36.06 s, found) | Parity |

### 3.2 Concurrent 3-Request Bursts (`C=3`)

| Workload (2 measured bursts) | Baseline (`seq1-b1024`) | Candidate (`seq3-b1024`) | Improvement |
| --- | ---: | ---: | ---: |
| **C3 Cold 4K** (3× unique prompts, 256 out tok) — Burst 0 wall / agg | 8.63 s / 89.0 tok/s | 11.30 s / 68.0 tok/s *(first batch-3 JIT/warmup)* | — |
| **C3 Cold 4K** — Burst 1 (steady state) wall / agg | 8.60 s / 89.3 tok/s | **5.57 s / 137.8 tok/s** | **1.54× faster** |
| C3 Cold 4K — Burst 1 TTFT (median / max) | 3.84 s / 6.72 s | **2.32 s / 2.91 s** | **1.7× med / 2.3× tail** |
| **C3 Warm 16K** (3× shared prefix, 128 out tok) — Burst 0 wall / agg | 3.49 s / 110.1 tok/s | **1.77 s / 217.2 tok/s** | **1.97× faster** |
| **C3 Warm 16K** — Burst 1 wall / agg | 3.52 s / 109.2 tok/s | **1.78 s / 210.7 tok/s** | **1.98× faster** |
| **C3 Warm 16K** — TTFT (median / max, Burst 0 & 1) | 1.30–1.28 s / 2.37–2.53 s | **0.22–0.19 s / 0.22–0.19 s** | **6.4× med / 12× tail** |
| C3 Warm 16K — Prefix Cache Hits (total across 3 reqs) | 49,152 (3 × 16,384) | 49,152 (3 × 16,384) | Parity (99.7 %) |

*Note on `C3 Cold 4K` Burst 0:* The single-request warmup only exercised batch size 1; Burst 0 was the first concurrent `batch=3` step (`11.30 s`), after which Burst 1 dropped to `5.57 s` (`137.8 tok/s`) with all three requests completing simultaneously (`5.37–5.57 s` vs. serialized `2.86 / 5.73 / 8.60 s` on `seq1`).

## 4. Quality & Agent Reliability
- **Scope rationale:** Because `seq3-b1024` uses the exact same image, weights, tokenizer, parsers, and prefix-cache engine as `seq1-b1024` (already qualified at 51–52/52 HA and 17/18 Hermes E2E earlier the same day), this isolated flag A/B verified functional vision, needle retrieval, and concurrent stability rather than repeating the 104-case HA rubric.
- **Vision smoke (`seq3-b1024`):** **PASS** (`"Links rot, rechts blau."` on synthetic red-left/blue-right PNG).
- **64K & 120K Needle retrieval (`seq3-b1024`):** **PASS** (`KUPFER-8743` and `SILBER-4192` both exact).
- **Speculative acceptance:** C1 acceptance stayed comparable (`0.28–0.35` on short/warm probes, `0.208` on 512-tok decode). Under `C3 Warm 16K`, batch-3 DSpark switched cleanly to `3` draft tokens (`0.22–0.24` accept rate), delivering `211–217 tok/s` aggregate output throughput.

## 5. Resources, Coexistence & Limits

| Metric | Baseline (`seq1-b1024`, 156 samples) | Candidate (`seq3-b1024`, 101 samples) |
| --- | ---: | ---: |
| Min Free VRAM GPU0 / GPU1 (MiB) | 4,280 / 3,386 | **4,356 / 3,398** |
| Max Used VRAM GPU0 / GPU1 (MiB) | 19,838 / 20,741 | 19,762 / 20,729 |
| GPU2 (RTX 5060 Ti) Used (MiB) | 479 (untouched) | 479 (untouched) |
| Peak GPU0 / GPU1 Temp (°C) | 90 / 92 | 91 / 90 |
| SW / HW Thermal Slowdown Samples (2 s poll) | 41 + 32 SW / 0 HW | 42 + 25 SW / 0 HW |
| Concurrent Stress during 64K Needle | *(verified earlier same day)* | **PASS** (TTS `6.035 s`, ASR `0.289 s` exact German, Embed `0.072 s` / 1024 dim) |
| Disk Usage on `ailab-ubuntu` | `19 GiB` (`/data/peaster-inkling-5246ccd`) | identical (zero additional weights/images) |

**Limits & Boot Failure Notes:**
- **`--max-num-batched-tokens 2048` (`seq3-b2048` and `seq2-b2048`):** Both containers exited during startup with `RuntimeError: Engine core initialization failed` in `AsyncMPClient` (`seq3-b2048-boot-failed.log`, `seq2-b2048-boot-failed.log`). The capture script saved only the outer 80-line traceback tail, so the exact inner worker exception line was above the captured tail, but the failure reproduced deterministically for both `max-num-seqs=3` and `max-num-seqs=2` at `2048` while `seq3-b1024` booted cleanly in `119.1 s` — consistent with Peaster's warning that `max-num-batched-tokens > 1024` overflows VRAM/KV-planner headroom on tight budgets.
- `seq3-b1024` has not yet been applied to `group_vars/all/llms.yml`; production remains on `seq1-b1024` with `--enable-prefix-caching` pending approval.

## 6. Restoration & Cleanup
- Canary containers stopped and removed (`seq3-b1024`, `seq3-b2048`, `seq2-b2048`).
- Production `Inkling-2-Mini-vLLM` (`--enable-prefix-caching`, `--max-num-seqs 1`, `--max-num-batched-tokens 1024`) reloaded via LlamaSwap; `/running` confirmed `['Inkling-2-Mini-vLLM', 'qwen3-embedding', 'qwen3-tts', 'whisper-large-v3-turbo-q8-crispasr']` all `ready` (`KV pool = 181,095` tokens, `1.38x`).
- Fresh `home-hermes` call via `https://litellm.kirelabs.org/v1` returned `RESTORE_OK`; TTS (`0.388 s`), ASR (`0.093 s`, `"Das Licht im Wohnzimmer ist eingeschaltet."`), and Embedding (`0.016 s`, 1024 dim) all passed (`restoration.json`).
- Zero differences across all 27 unrelated neighbor containers (`preflight-snapshot.json` vs. `restoration.json`).
- Temporary `/tmp/inkling-conc-bench-20261123` on `ailab-ubuntu` removed (`/` 71 GiB free, `/data` 717 GiB free).
