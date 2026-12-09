# Qwen4 engines vs. Inkling: HA Assist and shopping sorter (2026-12-09)

## 1. Verdict & Scope

This is a task-suite comparison of three engines. Each runs in three reasoning
modes (none, low, high) through two suites:

- the preliminary HA Assist suite (`ha-assist/v0.1`; 52 cases, 3 repeats in none and 2 in low/high);
- the shopping sorter suite (`shopping-sort/v2`; 41 items, 3 repeats, batch 4).

No Tier 1 serving matrix, VRAM or thermal measurement was taken. Latency is
end-to-end as the client sees it.

| Arm | HA pass | Unrequested | Wrong args | Tool errors | HA median/p90 s | Sort acc. (rules/general) | Missing | Sort median/p90 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Inkling none (= `home-ha`) | 96.8 % | 0 | 0 | 2 | 1.05 / 1.87 | 96.7 % (100/93) | 0 | 3.19 / 5.14 |
| Inkling low | 94.2 % | 0 | 0 | 4 | 0.84 / 1.32 | 95.9 % (100/92) | 0 | 2.16 / 3.72 |
| Inkling high (= `home-shopping`) | 94.2 % | 0 | 0 | 3 | 1.35 / 2.32 | 96.7 % (100/93) | 0 | 5.87 / 10.72 |
| QEngine none | 95.5 % | 5 | 0 | 0 | 1.79 / 2.00 | 97.6 % (100/95) | 0 | 0.30 / 0.32 |
| QEngine low | 98.1 % | 0 | 0 | 0 | 3.43 / 3.67 | 96.7 % (100/93) | 0 | 0.29 / 0.30 |
| QEngine high | 98.1 % | 0 | 0 | 1 | 3.48 / 3.85 | 95.1 % (100/90) | 0 | 0.29 / 0.30 |
| RustingStrata none | 89.7 % | 3 | 5 | 0 | 0.83 / 1.08 | 100 % (100/100) | 0 | 0.85 / 1.35 |
| RustingStrata low | 95.2 % | 2 | 2 | 1 | 0.97 / 1.56 | 99.2 % (100/98) | 0 | 1.45 / 2.58 |
| RustingStrata high | 98.1 % | 0 | 1 | 1 | 1.20 / 2.03 | 94.3 % (95/93) | 6 | 1.98 / 3.25 |

Column meanings:

- **Unrequested:** rows that called an action nobody asked for or changed an
  untouched device.
- **Wrong args:** rows that called the right action with arguments no accepted
  outcome allows.
- **Tool errors:** rows with an invalid or unknown tool call, including calls the
  model later corrected.

Findings:

- **HA in nothink (today's production mode).** Inkling stays best and safest:
  96.8 %, no unrequested action, 1.05 s.
  - QEngine none reaches 95.5 %, but 5 rows have unrequested actions. "Mach das an"
    switched on everything in the kitchen (3×). It also started an extra timer next
    to the scheduled command (2×).
  - RustingStrata none is the fastest (0.83 s) but the weakest: 89.7 %, with 8 rows
    of unrequested actions or wrong arguments.
- **HA with reasoning.** Three arms reach 98.1 %: QEngine low/high and RustingStrata
  high. Their latencies differ a lot: QEngine needs 3.4–3.5 s, RustingStrata high
  1.20 s. RustingStrata high is therefore the most interesting HA candidate: about as
  fast as Inkling none and 1.3 points better. It still has one wrong-argument row
  (a03: an announcement to the whole house instead of upstairs).
- **Sorter.** All arms keep the household rules at 100 % except RustingStrata high.
  It omitted 6 of 123 assignments, so in that mode it did not enforce the schema's
  length constraint. RustingStrata none sorted everything correctly in 0.85 s.
  QEngine produces no reasoning under `json_schema` (always ~69 output tokens);
  its three modes therefore differ only by sampling. Inkling high (production)
  reaches 96.7 % but is 3–20× slower than the Qwen engines.
- **Sample size.** With 104–156 HA rows and 123 sorter rows, differences of 1–3 rows
  (~1–2 points) are within the noise. The safety columns and the latency differences
  are more robust than small pass-rate gaps.

## 2. Tested Stacks

All arms were measured through llama-swap's OpenAI endpoint (`ailab-ubuntu.lan:9292/v1`,
the same upstream LiteLLM uses), with LiteLLM bypassed. Each engine runs exclusively on GPU0+GPU1; embedding, ASR and TTS stayed resident.

| Arm | Engine / build | Weights | Mode control |
|---|---|---|---|
| Inkling | vLLM Peaster `local/peaster-inkling:5c28b63` (image `sha256:43788e72…`), TP2, DSpark, prefix cache | Inkling-2-Mini (original checkpoint) | `chat_template_kwargs.reasoning_effort` none/low/high |
| QEngine | `ghcr.io/bpx03/qengine:2.1.0-vision` (`sha256:db4f3a45…`), TP2 over PCIe, 1 slot, FP8 KV, server default `--reasoning-effort high` | Qwen4-35B-A3B KF4 / Dense INT8 | `chat_template_kwargs` `enable_thinking` + `reasoning_effort` (off/low/high) |
| RustingStrata | v1.8.2 binary (`sha256:52ada220…`), layer split over both GPUs, Q8 KV, MTP off | Qwen4-35B-A3B UD-Q6_K + BF16 mmproj | as QEngine |

The profiles come from the working-tree `group_vars/all/llms.yml` (not yet committed). The RustingStrata profile needed `--allowed-hosts {{ llm_inference_host }}`. Without it the engine answers every request through llama-swap or LiteLLM with HTTP 403 "bad Host header". The first RustingStrata attempt (all 403) was discarded and rerun.

Sampling:

- **HA:** temperature 0.3 for every arm, as HA sends it. For Qwen, the Qwen4 alias
  values were added: top_p 0.95 and top_k 20 with thinking; top_p 0.8 and
  presence_penalty 1.5 without.
- **Sorter:** the production request without temperature for Inkling. Qwen got the
  alias sampling: temperature 1.0 with thinking, 0.7 without.

Exact request bodies are in each `manifest.json` and in `drive.py`.

## 3. Speed & Context Matrix

| Arm | HA completion tokens (median) | HA reasoning tokens (median) | Sort output tokens (median) |
|---|---:|---:|---:|
| Inkling none / low / high | 158 / 123 / 204 | 81 / 51 / 119 | 563 / 368 / 1053 |
| QEngine none / low / high | 57 / 81 / 93 | 0 / 21 / 32 | 69 / 69 / 69 |
| RustingStrata none / low / high | 47 / 66 / 89 | n/a | 58 / 114 / 170 |

- **Inkling** still reasons in `none` (soft hint in its template, known from earlier
  runs).
- **QEngine:** its HA latency in low/high (≈ 3.4 s) is not explained by reasoning
  length (~30 tokens). The likely cause is re-prefilling the ~9k-token Assist prompt
  on every round. This is an inference; prefill and cache counters were not recorded.
- **RustingStrata** does not report a reasoning-token split. Its output length grows
  with the mode, so it does reason.

## 4. Quality & Agent Reliability

Failing HA cases (count of failed rows):

| Arm | Cases |
|---|---|
| Inkling none | m06 ×2, i03 ×2, a03 |
| Inkling low | d09 ×2, d11, i03, d01, m06 |
| Inkling high | d01 ×2, a03 ×2, m06, i03 |
| QEngine none | d11 ×3 (everything in the kitchen on), d03 ×2 (blind "runter" → position 100), t06 ×2 (extra timer) |
| QEngine low | d03 ×2 |
| QEngine high | t07, m06 |
| RustingStrata none | d03 ×3, d11 ×3, t07 ×3 (timer increase without duration), i06 ×3, a03 ×2, m03 ×2 |
| RustingStrata low | d11 ×2, a03 ×2, d01 |
| RustingStrata high | d01, a03 |

Case meanings: `m06` is "Pause." (asks back instead of pausing), `d01`/`d11` are
vague light commands, `a03` is the upstairs announcement, `i03` the waste calendar
(invented tool `calendar`), `d09` two lights in one command, and `d03` the bedroom
blind down.

Sorter misses:

- **Inkling:** Gummibärchen and Teelichter → Woanders (all modes).
- **QEngine:** Gummibärchen, Laufsocken → Woanders; Tofu → no section.
- **RustingStrata low/high:** Laufsocken → Woanders.
- **RustingStrata high:** 6 omitted items.

## 5. Resources, Coexistence & Limits

- The HA suite is preliminary: synthetic cases, automatic reply checks, simplified
  tool results.
- During this comparison the scoring moved from v0 to v0.1. The stored rows were
  re-graded without new inference (`--rescore`), so all arms use identical scoring.
  The fixes:
  - t04 accepts "drei";
  - t06 accepts an English scheduled command;
  - wrong arguments are counted separately from unrequested actions.
- Only one run per arm, sequential on the live host, with no idle guard beyond
  the llama-swap state checks in `driver.log` (the right model was loaded before
  and after every suite). No VRAM, temperature or Tier 1 data were collected.
- Qwen arms use different sampling than Inkling (see §2). Inkling low/high reuse
  the production sampling.

## 6. Restoration & Cleanup

- **Deploys:** the llama-swap configuration was deployed twice (`llm-inference`):
  once to add both profiles and once for the RustingStrata host fix. Each deploy
  restarted llama-swap and the ASR/TTS containers.
- **Restore:** Inkling was loaded again afterwards. `home-ha` answered through
  LiteLLM, and `/running` lists Inkling, embedding, TTS and ASR as ready.
- **Not done:** no production alias changed; the `llms.yml` profiles remain an
  uncommitted working-tree change.
- **Raw data:** the rows contain only synthetic prompts and replies.
