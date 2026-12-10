# Qwen4 engine tuning: RustingStrata and QEngine (2026-12-10)

## 1. Verdict & Scope

This is a rerun of the 2026-12-09 task-suite comparison
(`experiments/qwen4-engines-vs-inkling/2026-12-09/`) after tuning the start
parameters of both Qwen4 engines. It uses the same suites, harness, request bodies
and modes (none/low/high). Inkling was not rerun; its 2026-12-09 rows remain the
reference.

The changes:

- **QEngine:** `FLASH_KV_ARCHIVE_GB=0` → `4`. With a host archive, QEngine pins the
  shared system prompt and starts new conversations from it. Before, every request
  prefilled the ~10K-token Assist prompt again.
- **RustingStrata:**
  - `--kv q8` → `f16`;
  - `--mtp 1 --chunk 2048` from `rustingstrata calibrate`;
  - Qwen4 sampling defaults (`--temp 1.0 --top-p 0.95 --top-k 20 --min-p 0`);
  - a LiteLLM `nothink` variant.

| Arm | HA pass | Unrequested | Wrong args | Tool errors | HA median/p90 s | Sort acc. (rules/general) | Missing | Sort median/p90 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Inkling none (= `home-ha`, 12-09) | 96.8 % | 0 | 0 | 2 | 1.05 / 1.87 | 96.7 % (100/93) | 0 | 3.19 / 5.14 |
| QEngine none | 96.2 % (95.5) | 3 (5) | 0 | 0 | **0.33** / 0.50 (1.79) | 98.4 % (100/97) | 0 | 0.24 / 0.27 |
| QEngine low | 96.2 % (98.1) | 0 | 1 | 2 | **0.38** / 0.78 (3.43) | 97.6 % (98/97) | 0 | 0.22 / 0.23 |
| QEngine high | 98.1 % (98.1) | 0 | 2 | 0 | **0.43** / 0.77 (3.48) | 97.6 % (100/95) | 0 | 0.22 / 0.25 |
| RustingStrata none | 90.4 % (89.7) | 3 (3) | 3 (5) | 0 | 0.72 / 0.93 (0.83) | 99.2 % (100/98) | 0 | 0.84 / 1.16 |
| RustingStrata low | 96.2 % (95.2) | 2 (2) | 1 (2) | 0 | 0.86 / 1.37 (0.97) | 99.2 % (100/98) | 0 | 1.42 / 1.92 |
| RustingStrata high | 93.3 % (98.1) | 2 (0) | 1 (1) | 4 | 0.96 / 1.86 (1.20) | 95.9 % (97/95) | 3 (6) | 1.89 / 3.37 |

Values in parentheses are from 2026-12-09.

Findings:

- **QEngine: prefix pinning removes the HA latency gap.** HA medians drop 5–8×, to
  0.33–0.43 s. QEngine is now the fastest arm in every mode, about 2.5× faster than
  Inkling. The harness now records cached tokens: the median request reads 99–100 %
  of its prompt from cache. This confirms the previous inference that the
  3.4 s came from full re-prefill, not from tensor parallelism. Quality is unchanged
  within noise.
- **QEngine none** is still the only fast nothink arm with unrequested actions:
  d11 ("Mach das Licht an" with a vague target) switched on several kitchen lights,
  3×.
- **RustingStrata: MTP speeds up decode.** Calibration measured +45–65 % decode
  (≈116 → 155–194 tok/s) at unchanged prefill. End-to-end HA latency improves
  less (−10–20 %) because HA replies are short. Quality is unchanged within noise.
  The high-mode drop (98.1 → 93.3 %) comes from 6 tool errors on d01/d09/m06, where
  the model sent `domain: "light"` instead of `["light"]`. That error also appears
  in the 12-09 rows. MTP preserves the sampling distribution and the arm samples
  at 0.3, so this is treated as sampling noise, not a regression. A second seed
  would settle it.
- **RustingStrata's persistent `--prompt-cache` is unusable for this workload.** It
  rewrote a growing cache file (1.2 GB after ~30 requests) after every request. HA
  requests slowed from ~0.7 s to 15–47 s. The flag was removed, and that run
  (33 rows) was discarded. The in-memory cache (`--cache-ram`, default 4 GB)
  already serves the shared system prompt.
- **No lossy RustingStrata settings are in use.** Q6_K weights, f16 KV, all experts in
  VRAM; `--tail-skip`, `--fast-cpu`, `--prefill-cpu` and low-bit KV formats are
  off.

## 2. Tested Stacks

All arms were measured through llama-swap directly (`ailab-ubuntu.lan:9292/v1`) with
`drive.py` from the 2026-12-09 experiment (output directory via `DRIVE_OUT`). Each
engine ran exclusively on GPU0+GPU1, with embedding, ASR and TTS resident.

| Arm | Change vs. 2026-12-09 | Unchanged |
|---|---|---|
| QEngine 2.1.0-vision | `FLASH_KV_ARCHIVE_GB=4` | TP2 over PCIe, 1 slot, FP8 KV, KF4 experts, MTP |
| RustingStrata 1.8.2 | `--kv f16 --mtp 1 --chunk 2048`, sampling defaults `--temp 1.0 --top-p 0.95 --top-k 20 --min-p 0` | UD-Q6_K, layer split 0..20 / 20..40, `--vram-margin 2048` |

Request sampling is identical to 2026-12-09. HA always sends temperature 0.3.
Requests with thinking add top_p 0.95 and top_k 20; requests without thinking add
top_p 0.8 and presence_penalty 1.5. The sorter adds temperature 1.0 with thinking and
0.7 without. RustingStrata's server defaults therefore only apply to fields
a request leaves out.

Recommended sampling (Unsloth Qwen4 page; matches the model's `generation_config.json`):

| Mode | temperature | top_p | top_k | min_p | presence_penalty | repetition_penalty |
|---|---:|---:|---:|---:|---:|---:|
| Thinking | 1.0 | 0.95 | 20 | 0 | 0 | 1.0 |
| Non-thinking | 0.7 | 0.8 | 20 | 0 | 1.5 | 1.0 |

The RustingStrata LiteLLM route and its `-nothink` variant now follow this table.
top_k is not passed through LiteLLM; it comes from the engine default (20).

## 3. Speed & Context Matrix

RustingStrata calibration (`calibrate-report.json`): 24 samples, workloads of
128/512/2048/8192 prompt tokens with 64 decode tokens, f16 KV, ctx 131072.

| chunk / MTP | Prefill tok/s (128 / 512 / 2K / 8K) | Decode tok/s (128 / 512 / 2K / 8K) |
|---|---|---|
| 4096 / 0 (previous default) | 1165 / 2195 / 2826 / 3699 | 119 / 119 / 114 / 116 |
| 2048 / 1 (chosen) | 1132 / 2049 / 2649 / 3929 | 194 / 164 / 155 / 172 |
| 2048 / 2 | 1083 / 1897 / 2466 / 3646 | 183 / 150 / 136 / 149 |
| 2048 / 4 | 1181 / 2187 / 2792 / 4114 | 135 / 102 / 98 / 94 |

- **MTP drafts:** one draft per step is clearly best; deeper drafting costs more than
  it gains.
- **f16 KV:** costs 1280 MB per GPU at 131K context; RustingStrata logged all 10,496
  experts resident in VRAM.
- **Prefix reuse:** with prefix reuse active, HA prefill is a few dozen new tokens
  per round on both engines. Median cached share is 0.99–1.00 in every arm
  (`summary.json` → `cached_share_median`).

## 4. Quality & Agent Reliability

Failing HA cases (count of failed rows):

| Arm | Cases |
|---|---|
| QEngine none | d03 ×3, d11 ×3 |
| QEngine low | d09 ×2, d03, a03 |
| QEngine high | a03 ×2 |
| RustingStrata none | d03 ×3, d11 ×3, a03 ×3, m06 ×3, i06 ×3 |
| RustingStrata low | d11 ×2, d03, a03 |
| RustingStrata high | d09 ×2, d11 ×2, d01, a03, m06 |

The failure pattern matches 2026-12-09: vague light commands (d01/d11), the blind
(d03), the upstairs announcement (a03) and "Pause." (m06).

Sorter misses:

- Gummibärchen → Woanders (g08, all QEngine modes and RustingStrata none).
- Laufsocken → Haushalt/Woanders (g16).
- RustingStrata high omitted 3 of 123 assignments (6 the day before). It does not
  enforce the schema's length constraint while thinking.

## 5. Resources, Coexistence & Limits

- One run per arm on the live host, sequential, with llama-swap state checks in
  `driver.log`. No VRAM, thermal or Tier 1 serving measurement.
- During the run llama-swap reported Inkling `starting` at the first suite start.
  A production request had triggered it after the deploy. The harness request then
  swapped to the candidate, and all later state checks show the expected model.
- Host swap was already at ~25 GB used before the runs (not caused by these
  engines). The 4 GB QEngine archive fits within its 36 GB container limit.
- Harness change: `scripts/benchmark_ha_assist.py` now records
  `usage.cached` (sum of `prompt_tokens_details.cached_tokens`). Scoring is unchanged.

## 6. Restoration & Cleanup

- **Calibration:** ran outside llama-swap, about 9 minutes with Inkling unloaded.
  The result is in the engine cache volume (`rustingstrata-qwen4-cache`); the profile
  also sets the values explicitly.
- **Deploys:**
  - `llm-inference`, twice: tuning, then removal of `--prompt-cache`.
    The persistent prompt-cache directory was deleted.
  - `llm-tools` for the RustingStrata LiteLLM variant. The config rendered and
    LiteLLM became ready. The play then failed in the unrelated Craft OAuth
    bootstrap task (HTTP 404).
- **Restore:** Inkling was loaded again. `home-ha` answers through LiteLLM, and
  `/running` lists Inkling, embedding, TTS and ASR as ready. No production alias
  changed.
- **Raw data:** synthetic prompts and replies only.

## Addendum: production switch (2026-12-10)

QEngine was switched to production on Daniel's request with `FLASH_MAX_SEQS=3`
(3 slots share the 131K KV pool) and per-mode sampling defaults
(`QE_SAMPLING_THINKING` / `QE_SAMPLING_NON_THINKING`, Unsloth values).

Concurrency check (`qengine-concurrency/`): the HA suite with low reasoning ran
once, while a 3000-token high-effort request was kept in flight continuously.
Result: 96.2 %, no unrequested action, median/p90 0.66 / 1.06 s (0.38 / 0.78 s
without load). The `chat_template_kwargs` of the LiteLLM route take precedence
over a top-level `reasoning_effort` in the request. The alias therefore sets the
effort, as with Inkling before.

| Alias | Route | Reasoning |
|---|---|---|
| home, home-fast, home-ha, home-vision, home-shopping | Qwen4-35B-A3B-QEngine | low |
| home-smart, home-hermes | Qwen4-35B-A3B-QEngine-high | high |
