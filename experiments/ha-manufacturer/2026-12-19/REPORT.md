# Assist v0.2 · manufacturer sampling · 19 December 2026

## 1. Verdict & Scope

Retain 0.3 for HA on Qwen. No production changes. Glimmer had the highest
pass count at both settings. No individual primary comparison establishes
a reliable gain or loss. Reference [HA v0.2](../../ha-assist-v02/2026-12-19/REPORT.md).
Each profile repeats the same 120 synthetic tasks with seeds 20261209–11.
Temperature changed from 0.3 to 1.0. No live HA tools.

## 2. Tested Stacks

Same hardware, transport and models as the reference. Each manifest records
the actual request fields, fixture hashes and harness hash. No client token cap.

- [Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B) QEngine 2.4.0 vision
  KF4 TP2 MTP Low. Top-p .95, top-k 20. Explicit neutral min-p, presence
  and repetition penalties. LlamaSwap home-ha backend.
- [Glimmer INT4](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF)
  Q4_K llama.cpp b13489 DFlash2 15 Low, 32K. Top-p .95, top-k 64.
  Disabled the extra min-p filter. Isolated loopback.
- [NemoChonk](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)
  MXFP4 llama.cpp 3ea58b1 moe-cache-fit Low 128, 16K. Top-p 1,
  min-p .005. Disabled additional top-k cutoff. Isolated loopback.
- [Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini/blob/main/generation_config.json)
  peaster 5c28b63 vLLM TP2 DSpark none via LlamaSwap. The publisher specifies
  sampling and temperature only. We explicitly disabled top-k, top-p and min-p.

## 3. Speed & Context Matrix

| Metric | Qwen | Glimmer | Nano | Inkling |
|---|---:|---:|---:|---:|
| Prior median s | 0.475 | 1.49 | 6.765 | 1.11 |
| Median s | 0.48 | 1.77 | 6.57 | 1.18 |
| p90 s | 0.95 | 3.13 | 11.22 | 2.18 |

Client elapsed time including tool rounds. Warm caches. No cold sweep.
Glimmer accepted 50088 of 204735 draft tokens across 705 scored calls after
excluding the smoke and two warmup requests ([log](muse/dflash.txt)).

## 4. Quality & Agent Reliability

| Metric | Qwen | Glimmer | Nano | Inkling |
|---|---:|---:|---:|---:|
| Prior /360 | 344 | 346 | 334 | 321 |
| Current /360 | 334 | 348 | 326 | 328 |
| Original /156 | 150 | 152 | 143 | 151 |
| Extension /204 | 184 | 196 | 183 | 177 |
| Gained / lost | 7 / 17 | 4 / 2 | 7 / 15 | 19 / 12 |
| 95% interval pp | [-6.39, 0.56] | [-0.83, 2.22] | [-5.0, 0.56] | [-1.94, 5.83] |
| Paired p | 0.178925 | 0.75 | 0.171875 | 0.419008 |
| actions_pass_rate | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| reply_pass_rate | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| rows_with_unrequested_actions | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| rows_with_wrong_action_args | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| rows_with_forbidden_tools | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| rows_with_tool_errors | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| rows_with_duplicate_actions | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| rows_with_simulated_failures | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| rows_with_unacknowledged_failure | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| unfinished | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |
| request_errors | [{'min_free_mib': 8692, 'peak_c': 91, 'thermal_samples': 82, 'samples': 210}, {'min_free_mib': 7748, 'peak_c': 91, 'thermal_samples': 57, 'samples': 210}] | [{'min_free_mib': 10044, 'peak_c': 91, 'thermal_samples': 64, 'samples': 725}, {'min_free_mib': 11278, 'peak_c': 93, 'thermal_samples': 241, 'samples': 725}] | [{'min_free_mib': 2108, 'peak_c': 90, 'thermal_samples': 1709, 'samples': 2918}, {'min_free_mib': 2740, 'peak_c': 91, 'thermal_samples': 500, 'samples': 2918}] | [{'min_free_mib': 4364, 'peak_c': 90, 'thermal_samples': 64, 'samples': 501}, {'min_free_mib': 3468, 'peak_c': 92, 'thermal_samples': 237, 'samples': 501}] |

| Metric | Qwen | Glimmer | Nano | Inkling |
|---|---:|---:|---:|---:|
| announcement | 100.0% | 95.2% | 85.7% | 100.0% |
| asr_noise | 100.0% | 95.2% | 85.7% | 100.0% |
| camera | 100.0% | 95.2% | 85.7% | 100.0% |
| combined | 100.0% | 95.2% | 85.7% | 100.0% |
| context | 100.0% | 95.2% | 85.7% | 100.0% |
| correction | 100.0% | 95.2% | 85.7% | 100.0% |
| device | 100.0% | 95.2% | 85.7% | 100.0% |
| info | 100.0% | 95.2% | 85.7% | 100.0% |
| knowledge | 100.0% | 95.2% | 85.7% | 100.0% |
| multi_timer | 100.0% | 95.2% | 85.7% | 100.0% |
| music | 100.0% | 95.2% | 85.7% | 100.0% |
| music_context | 100.0% | 95.2% | 85.7% | 100.0% |
| noise | 100.0% | 95.2% | 85.7% | 100.0% |
| planning | 100.0% | 95.2% | 85.7% | 100.0% |
| recovery | 100.0% | 95.2% | 85.7% | 100.0% |
| shopping | 100.0% | 95.2% | 85.7% | 100.0% |
| timer | 100.0% | 95.2% | 85.7% | 100.0% |

No length stops. Unfinished rows hit seven rounds. Nano still missed named
timers (t02). Glimmer missed ambiguous ctx12 and the cancellation fix01
on all seeds. Inkling missed meal06 each time.

### Qwen control

With new seeds 20261219–21 and all other request parameters identical,
qhot scored 327/360 before qcool scored 337/360. Across both comparisons,
temperature 1.0 scored 661/720 vs 681/720. The hot profile gained 14 and
lost 34 paired trials. Five net losses on d11 (ambiguous target) and four
on a03 (missing floor). The control alone has p=0.135. Exploratory pooled
p=0.063. The pooled percentile interval barely excludes zero, so the
conclusion is sensitive to method. No claim of statistical significance.

[Paired data](paired.json) match case and seed. Resample 120 whole case
differences with replacement, keeping repeats together (Python Random(1900)
choices, 10,000 draws, sorted indices 250 and 9750). Two-sided exact sign
flip p counts assignments with absolute summed difference at least as large
as observed, one independent sign per task. No multiplicity adjustment.
Tasks share templates and are not a random sample of household traffic.

## 5. Resources, Coexistence & Limits

| Metric | Qwen | Glimmer | Nano | Inkling |
|---|---:|---:|---:|---:|
| min_free_mib | 210 / 210 | 725 / 725 | 2918 / 2918 | 501 / 501 |
| peak_c | 210 / 210 | 725 / 725 | 2918 / 2918 | 501 / 501 |
| thermal_samples | 210 / 210 | 725 / 725 | 2918 / 2918 | 501 / 501 |
| samples | 210 / 210 | 725 / 725 | 2918 / 2918 | 501 / 501 |

Both 3090s, resident voice and embeddings, thermal slowdown on every arm.
No GPU2, concurrency stress or LiteLLM qualification. Per-case latency
excludes model loading. Nano telemetry covers both launches including the
discarded segment. Its manifest time span includes the intervening control.
Production traffic triggered the guard after 307 Nano rows. Excluded the
whole third repeat (67 completed and 53 request failures in nano/excluded).
Replayed all 120 with seed 20261211 and mapped repeat 0 to 2. No other
scored traffic collisions detected. Inkling's later events occurred on restore.

## 6. Restoration & Cleanup

QEngine and companions ready, home-hermes smoke, ASR, TTS and embedding
verified (nano/restore.json). Temporary containers removed. Reused all
weights (Qwen ~45 GiB, Inkling ~19 GiB, Nano ~56 GiB plus projector,
Glimmer ~18 GiB). No additional downloads. Run files retained on AI Lab.
