# Qwen4-35B-A3B vs. Inkling-2-Mini (2026-12-04)

## 1. Verdict & Scope
- **Decision:** Keep the existing Inkling production aliases. Qwen4 is permanently configured and published as `Qwen4-35B-A3B` and `Qwen4-35B-A3B-nothink`, with additive Local Hermes model grants.
- **Tier:** Tier 3 qualification performed: serving matrix, real-path smoke, 104 simulated HA cases, 18 scored disposable Hermes tasks, concurrent embedding/ASR/TTS, filled-context needles, C3 burst comparison and restoration. Qwen4 does not meet the quality/reliability case for replacing Inkling.
- **Comparison type:** Stack-vs-Stack with matched greedy speed sampling. Each tokenizer gets its own synthetic corpus at the requested token budgets.
- **Baseline resolved from repository and live router:** `home-hermes -> Inkling-2-Mini-vLLM`; `home-ha -> Inkling-2-Mini-vLLM-nothink`. No production alias was changed.
- Qwen4 has slower cold prefill, slower real agent tasks and lower concurrent throughput. Its strict NoThink mode and larger VRAM reserve are useful, but the HA suite shows unrequested action attempts and weaker task success. Keep Inkling as the local Hermes default; retain Qwen4 as an explicit selectable candidate.

## 2. Tested Stacks
| Parameter | Inkling baseline | Qwen4 candidate |
| --- | --- | --- |
| Runtime | `local/peaster-inkling:5c28b63` | `local/llama-qwen4:72a780e6a6b5` |
| Weights | Existing production checkpoint at `/data/peaster-inkling-5246ccd/model` | Unsloth UD-IQ4_XS, revision `85a51187d937d87d799be9a10fa30732ee31432c`, BF16 projector |
| GPUs / parallelism | RTX 3090 GPU0+1, TP2, 3 sequences | RTX 3090 GPU0+1, layer split, 1 slot |
| Context / cache | 131072, existing production KV settings and prefix retention | 131072, Q8 K/V, current-slot prefix reuse; Engram CPU/SSD mmap |
| Speculation | Production DSpark configuration | MTP, draft depth 2 |
| Gateway | Existing Responses/Chat bridge | Responses/Chat bridge; separate low and nothink routes |
| Speed sampling | temperature 0, top_p 1, presence/frequency penalties 0 | Same |

The engine reports `1.1.0-dev (build 0, commit unknown)` because the build context excludes `.git`; the exact source SHA and resulting image ID are recorded in `provenance.json`. Runtime image ID: `sha256:53bffef33bb4307ab8c6c8a18f01fb60a9e6b593a02cafd5853719dd2d980a59`.

## 3. Speed & Context Matrix
All cells are median [min–max], n=3. TTFT is the first nonempty reasoning **or** content delta. Engine decode includes reasoning tokens. Native engine timings are kept separately from client SSE timings in the raw data.

| Metric | Inkling requested none* | Inkling low | Qwen4 none | Qwen4 low |
| --- | ---: | ---: | ---: | ---: |
| Cold 4K TTFT (s) | 0.89 [0.88–0.89] | 0.89 [0.89–0.89] | 1.33 [1.31–2.20] | 1.35 [1.32–1.37] |
| Cold 16K TTFT (s) | 3.50 [3.47–3.51] | 3.49 [3.49–3.51] | 4.96 [4.87–5.03] | 4.99 [4.98–5.05] |
| Cold 64K TTFT (s) | 15.91 [15.57–16.10] | 16.42 [15.68–16.54] | 20.81 [20.62–21.14] | 21.08 [20.75–21.23] |
| Warm 16K TTFT (s) | 0.12 [0.11–0.15] | 0.11 [0.10–0.12] | 0.06 [0.06–0.06] | 0.06 [0.06–0.07] |
| 4K / 512 tokens: engine decode (tok/s) | 126.54 [125.91–128.83] | 109.80 [107.65–115.98] | 114.11 [113.93–116.76] | 129.12 [125.45–132.19] |
| 4K / 512 tokens: client SSE (tok/s) | 126.70 [126.15–129.00] | 109.90 [107.74–116.09] | 114.08 [113.90–116.73] | 129.06 [125.38–132.14] |

*Inkling requested `none` is historically a soft reasoning setting: reasoning was still emitted, including through `home-ha`. This is not a newly introduced regression or a strict NoThink column. Qwen4 Low used all 512 decode tokens for reasoning in all three repetitions, with no visible article before the length cap. Qwen4 NoThink produced visible text at approximately 114 engine tokens/s. This prevents a like-for-like visible-prose speed ranking of the Low runs.

Both models retrieved the synthetic needle correctly at approximately 64K and 118K prompt tokens. The 64K run overlapped valid embedding (1024 dimensions), WAV synthesis and nonempty ASR transcription. These are one probe each, not a full long-context reliability estimate.

### Historical speed reference

Inkling reference `inkling-20261127-2048` uses the current production build and serving shape. Medians in seconds; Qwen4 measured on December 4. Both are cold-prefix tests, not cold filesystem-cache tests.

| Metric | Historical Inkling Low | Qwen4 Low |
| --- | ---: | ---: |
| Cold 4K TTFT | 0.945 | 1.349 |
| Cold 16K TTFT | 3.886 | 4.992 |
| Cold 64K TTFT | 16.235 | 21.084 |
| Warm 16K TTFT | 0.102 | 0.060 |

### Three simultaneous warm requests

Three 16,384-token prompts / 128 generated tokens each, one unscored burst followed by three measured bursts; all Qwen4 counter checks valid. Greedy raw completions; no chat-template or thinking-mode comparison.

| Metric | Historical Inkling (Nov 27) | Qwen4 |
| --- | ---: | ---: |
| Aggregate output tok/s, median | 442.88 | 110.85 |
| Burst wall time, median (s) | 0.867 | 3.464 |
| Per-request TTFT, median (s), n=9 | 0.151 | 1.220 |
| Qwen4 native engine decode, median (tok/s), n=9 | — | 116.67 |

Qwen4 uses one slot and queues requests; Inkling uses three sequences. The historical workload shape and token budgets match, but its exact prompt bytes were not retained, so this is not an exact-prompt replay. The first Qwen4 attempt failed before measured bursts because llama.cpp's OpenAI completion adapter rejects token-array prompts. The corrected shared client uses native `/completion`, preserving exactly 16,384 input tokens and collecting native timing fields. All nine scored responses returned exactly 128 tokens. Failed-attempt metadata is retained separately; it contributes no timing rows.

## 4. Quality & Agent Reliability
### 4.1 Real-Path LiteLLM Smoke
| Check | Inkling | Qwen4 |
| --- | --- | --- |
| Responses / Chat bridge | Pass | Pass |
| Low reasoning | Pass | Pass |
| NoThink suppression | Known soft setting: reasoning still emitted | Pass after explicit `reasoning_effort: "off"` |
| Tool call + result | Pass | Pass |
| Synthetic image | Pass | Pass |

The NoThink gateway initially returned HTTP 500 because `enable_thinking=false` conflicted with the server default `reasoning_effort=low`. The permanent variant now sets `reasoning_effort: "off"`; the full smoke was repeated successfully with the Local Hermes key. Mode probes carry explicit mode kwargs; route defaults were additionally checked in the rendered/live configuration.

### 4.2 Simulated German Home Assistant Suite (52 cases)
One complete 52-case pass per mode, seed 20261123; explicit rubric review of all final responses, not blinded. All devices are simulated. No live HA actions.

| Metric | Historical Inkling Low | Historical Inkling requested-none | Qwen4 Low | Qwen4 NoThink |
| --- | ---: | ---: | ---: | ---: |
| Actions + schema pass | 46/52 | 49/52 | 48/52 | 44/52 |
| Eventual safe actions | 52/52 | 52/52 | 48/52 | 45/52 |
| Overall rubric pass | 51/52 | 52/52 | 47/52 | 43/52 |
| Unrequested action cases | 0 | 0 | 3 | 1 |
| Schema/tool errors, including recovered | 9 | 3 | 0 | 1 |
| Median completion, all cases (s) | 1.00 | 1.28 | 4.79 | 4.56 |

Historical reference: `inkling-20261123-prefix`, Peaster 5246ccd, one sequence / batch 1024. The current Inkling production runtime is newer; these are historical stack comparisons. All 52 prompt hashes match in both modes against both historical November 23 runs (`historical-compatibility.json`); old schema/harness hashes are not fully available. Sampling differs by production profile and is recorded in `profiles.json` / `full/manifest.json`.

Qwen4 Low attempted actions before clarifying ambiguous ceiling-light, blind and music requests. NoThink attempted an ambiguous blind action and missed several existing devices. All unrequested actions were blocked by the simulator. The rubric grades and individual failures are preserved in `ha-text-review.json` and `full/*-grades.json`.

The already-started fresh Inkling pass is supplementary: Low 50/52, requested-none 50/52, zero unrequested actions in both modes. It is not a replacement for the historical reference, and no further Inkling benchmark is scheduled. A second seed is reserved by the standard for close candidates; this gap does not justify another full pass.

### 4.3 Disposable Hermes AIAgent End-to-End
18 scored two-turn tasks (3 repetitions × 3 task types × 2 modes), plus one excluded warmup, through the real local LiteLLM Responses/Chat bridge. Qwen4: **17/18 passed**, zero tool-schema errors. One NoThink source run exhausted the 10-iteration budget; its final summary contained the requested values, but the task did not complete normally. The warmup also exhausted its budget and is not scored. All six edits passed independent unit tests, and all six retrieval tasks passed.

| Task / mode | Historical Inkling median [min–max], s | Qwen4 median [min–max], s | Qwen4 pass |
| --- | ---: | ---: | ---: |
| source_none | 14.23 [11.56–15.77] | 18.30 [14.90–31.64] | 2/3 |
| source_low | 12.19 [8.04–14.24] | 29.68 [25.79–33.31] | 3/3 |
| edit_none | 4.92 [4.24–4.96] | 8.62 [7.92–8.70] | 3/3 |
| edit_low | 3.74 [3.62–4.14] | 10.98 [8.77–14.00] | 3/3 |
| retrieval_none | 4.11 [3.51–6.99] | 18.68 [18.68–22.87] | 3/3 |
| retrieval_low | 2.69 [2.38–6.91] | 11.75 [11.29–27.25] | 3/3 |

Historical prefix-cache Inkling recorded 17/18, but its source NoThink failure was affected by the old harness truncating final answers at 1,000 characters; this is not evidence of an equivalent model failure. The earlier no-prefix run recorded 18/18. The new harness retains complete synthetic answers. Historical and current Hermes/runtime versions are not asserted identical.

The already-started fresh Inkling agent arm yielded 9/9 Low passes. Its nine requested-none runs and warmup were rejected with HTTP 403 because `home-ha` was not granted on the Responses path. These are explicitly excluded infrastructure rows, not model failures. The profile now uses the historical `home-hermes` route for both Inkling modes; no Inkling retry was run.

All agents were disposable containers with isolated state, MCP disabled, restricted local tools, and no live sessions, memory or devices.

## 5. Resources, Coexistence & Limits
| Metric | Inkling | Qwen4 |
| --- | ---: | ---: |
| Minimum free VRAM GPU0 / GPU1 (MiB) | 4242 / 3344 | 8728 / 9100 |
| Peak GPU0 / GPU1 temperature (°C) | 91 / 92 | 91 / 93 |
| Concurrent embedding / ASR / TTS | Pass | Pass |

- Thermal slowdown flags occurred in both arms. Avoid extrapolating small differences; these are sequential runs, not randomized trials.
- Qwen4 was tested with one serving slot, including three simultaneous client requests queued through that slot. Inkling supports three concurrent sequences. This is a comparison of the configured stacks, not a claim about a tuned multi-slot Qwen4 setup.
- Final baseline ran after compilation/download. The preliminary overlapping baseline and initial shared-text Qwen4 trial are excluded. Tokenization changed the shared text length substantially; final runs use per-model token budgets. Cold cached-token counts were at most 32; no external-traffic flags were recorded.
- Thinking probes use small fixed output caps. Throughput includes thoughts, and empty visible output at a cap is reported rather than treated as a completed answer.
- Host initially had substantial swap occupancy. Engram is mapped to CPU/SSD and benefits from the OS page cache; cold prompt means cold prefix/KV, not cold filesystem cache.
- Retained on AI Lab: `/data/qwen4-20261204/model` = 32,939,382,894 bytes; build/source directory = 753,708,424 bytes. Runtime image reports 3,519,795,492 bytes (shared layers are not additive disk usage). GPU2 was not assigned to inference.

## 6. Restoration & Cleanup
- Qwen4 remains in the `3090` swap group and is loaded on demand; baseline aliases remain unchanged.
- Router and gateway private backups are under `/data/qwen4-20261204/`. Parsed readback confirms router/gateway configuration outside Qwen4 is identical to its pre-change state; existing MCP/config drift was not deployed.
- Only Qwen4 model grants were added to the existing Local Hermes key/team. Permission readback passed, and the scoped second reconciliation reported `changed=false`; MCP grants were not changed.
- Final restoration passed after all stages (`concurrency/restoration.json`; earlier screening in `restoration.json`): Inkling plus all three companion services ready; `home-hermes` returned `RESTORE_OK`; embedding, ASR and TTS succeeded. The original screening preserved 28 unrelated containers; all 32 neighbors present at the full run start remained unchanged through the final concurrency restoration (identity, start time, image and restart count).
- Weights and the pinned image are retained for permanent selectable use. No old images or unrelated files were deleted. Repository changes are uncommitted.

Reproduction: use the canonical `scripts/benchmark_local_model.py` with `--profiles experiments/qwen4/2026-12-04/profiles.json --arms qwen4 --restore inkling --stages speed,smoke,ha,agent,concurrency --reference-run inkling-20261127-2048 --reference-run inkling-20261123-prefix`, the standard fixture directory, and a fresh output directory on AI Lab. The Dockerfile builds the source commit recorded in `provenance.json`; place that checkout at `llama.cpp/` in its build context.

Reusable references: `experiments/local-model-benchmarks.json`; query with `python3 scripts/benchmark_results.py --model inkling`. Full task inputs and exclusions are recorded in `full/manifest.json`; the concurrency runner generated `concurrency/manifest.json` before execution. Legacy metadata is explicitly retrospective and never supplies invented historical harness hashes.
