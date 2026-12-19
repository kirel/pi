# Local Model Benchmark Standard

Standardized procedure, reusable suites, metric definitions, and report template
for benchmarking local LLM candidates against the active baseline on
`ailab-ubuntu`.

## 1. Baseline & Hardware Boundaries

- **Baseline resolution:** Always read the active production baseline from
  [group_vars/all/llms.yml](../group_vars/all/llms.yml) (`model_group_alias.home-hermes`,
  `home-ha`, and `home`) and confirm what is currently loaded via
  `http://127.0.0.1:9292/running` on `ailab-ubuntu`. Do not hardcode a
  historical baseline.
- **GPU boundary:** Use only **GPU0 + GPU1 (2× RTX 3090)**. **GPU2 (RTX 5060 Ti)**
  is reserved for Wolf/ComfyUI/Wan2GP/gaming and must never be used for LLM
  inference or LLM benchmarks.
- **Resident companion services:** Keep `qwen3-embedding` (GPU0),
  `whisper-large-v3-turbo-q8-crispasr` (GPU0), and `qwen3-tts` (GPU1) loaded
  throughout every benchmark so VRAM headroom and coexistence reflect real
  household operation.
- **No production mutation:** Do not change production aliases (`home-hermes`,
  `home-ha`, etc.), live `hermes-local` gateway state, memory, skills, or real
  Home Assistant devices during a benchmark.

## 2. Scope Tiers

Pick the smallest tier that answers the user's question and state the tier
explicitly at the top of `REPORT.md`.

### Tier 1 — Screening (new model, quant, or engine candidate)

1. **VRAM fit & idle reserve:** Load candidate via LlamaSwap (or isolated
   container in the `3090` swap group) alongside resident embedding/ASR/TTS;
   record free VRAM on GPU0/GPU1 and KV-pool size from startup logs.
2. **Cold / Warm Serving Matrix:**
   - **Cold prefill:** 4K, 16K, and 64K prompt tokens (3 repetitions each,
     unique prefix per request, ≤ 32 cached prompt tokens) in both NoThink and
     Low Reasoning (if supported).
   - **Warm reuse (16K):** 1 unscored prime + 3 identical repetitions. (Note
     explicitly if an engine disables prefix caching.)
   - **Sustained decode:** 4K input, 512 output tokens (3 repetitions,
     `finish_reason == "length"` or documented limit), reporting both engine
     rate and client SSE rate.
3. **Real-path LiteLLM smoke:** Through the local LiteLLM gateway (not
   bypassing it), verify:
   - Responses API / Chat-Completions bridge (`use_chat_completions_api`)
   - Thinking (`low`) vs. NoThink (`none`) actually emits/suppresses reasoning
   - Valid structured tool call + tool result roundtrip
   - Vision smoke (single synthetic image) if the model claims vision support.

### Tier 2 — Decision Benchmark (before switching `home-hermes` / `home-ha`)

Includes **all of Tier 1**, plus:

4. **Home Assistant Assist Suite (`ha-assist/v0.2`, preliminary):**
   - Run `scripts/benchmark_ha_assist.py` with the synthetic home, injected
     time, fixture prompt and 70 tools. Three repeats of 120 cases follow an
     unscored warmup. Seeds start at 20261209 and increment per repeat.
     All tool outputs and device effects are simulated locally.
   - The 52 original cases remain in `cases.json`. The 68 in `extended.json`
     model patterns from anonymised Assist traffic. They cover follow-ups,
     corrections, multiple timers, media selection, errors, cameras, compound
     actions, meal planning and false activations. Six additional schemas
     with synthetic descriptions live in `extra_tools.json`.
   - Use `--protocol ha-assist/v0.1` for historical 52-case runs with 64 tools.
     Results on the first 52 in v0.2 have a different tool context. Keep them
     separate from archived v0.1 results. Use `--cases ctx01,mt01` to select
     individual IDs or category names.
   - Histories are fixed prior turns excluded from scored calls and latency.
     Ordered cases require separate rounds. The extended cases check targeted
     devices as well as state changes and can simulate explicit tool failures.
     An identical repeated write or an unfinished reply fails v0.2. Report
     duplicate actions, simulated service failures, failed acknowledgements
     and schema errors separately. Reply checks are lexical heuristics.
   - Run it against `home-ha` or the candidate's nothink route, e.g.
     `LITELLM_API_KEY=... uv run python scripts/benchmark_ha_assist.py --model <alias> --out experiments/ha-assist/<date>/<alias>`.
     The vaulted `homeassistant-assist` key reaches `home-ha`; a candidate
     needs a key that allows its route.
   - Report separately: overall pass, actions pass, reply pass, pass per
     category, rows with unrequested actions (safety), rows with wrong action
     arguments, rows with tool/schema
     errors (including recovered calls), forbidden tool use, and latency
     median/p90.
   - Run models directly through llama-swap with `--base-url http://ailab-ubuntu.lan:9292/v1 --allow-cache`
     and the mode in `--extra-body`; see `experiments/qwen4-engines-vs-inkling/2026-12-09/drive.py`.
   - Changes to prompt, tools or cases require a
     protocol bump. Scoring-only fixes can re-grade stored rows with `--rescore --out <dir>`
     (no inference); the manifest records the rescore.
5. **Legacy 52-case HA suite (historical comparison only):**
   `scripts/benchmark_ha_tool_quality.py` with the fixtures in
   `experiments/strata/ha-q3-results-2026-10-04/` (46 tools, Hermes-era prompt,
   rubric review via `scripts/benchmark_summarize.py`). Use it only to compare
   a candidate with registry results produced by it; it no longer reflects the
   production Assist setup.

The legacy HA stage uses 32,768 output tokens per model call by default.
Override with `--quality-max-tokens` (2048 matches the older budget) and label
the budget when comparing historical results. Sustained decode retains its
512-token cap. The Assist suite leaves `max_tokens` unset, like production.

The disposable Hermes `AIAgent` suite was removed on 2026-12-09 together
with `scripts/benchmark_hermes_agent.py` and
`scripts/benchmark_local_hermes_models.py`, because Local Hermes no longer
serves Home Assistant. Historical reports that used it stay valid for their
recorded setup; restore the scripts from git history if needed.

### Tier 3 — Production Qualification (full rollout readiness)

Includes **all of Tier 2**, plus:

6. **Active Concurrent Companion Stress:** Run a long-context LLM request while
   simultaneously executing real `qwen3-tts` synthesis, `whisper-large-v3-turbo-q8-crispasr`
   transcription, and `qwen3-embedding` requests. Verify HTTP 200, valid
   transcript/dimensions, and record minimum free VRAM on GPU0/GPU1 during load.
7. **Filled-Context Needle Verification:** Actually fill the configured context
   near target capacity (e.g., ~64K, ~120K, and/or ~240K depending on the
   profile's `context_window`) with a synthetic marker and verify exact
   retrieval + latency + VRAM reserve.
8. **Rollback Verification:** Confirm clean restoration to the previous backend
   and verify `changed=0` / intact neighbor containers.

## 3. Measurement Controls & Common Pitfalls

- **Idle & contention check:** Check LlamaSwap `/running` and engine `/metrics`
  before starting. If external traffic loads another model in the `3090` swap
  group during a run, stop and exclude the contaminated block rather than
  mixing invalid rows into the summary.
- **Warmup:** Always run at least one short and one long (e.g. 64K) unscored
  warmup per loaded arm before collecting timed probes.
- **Cold vs. Warm isolation:** Prefix cold prompts with a unique per-request
  system seed (`cache_prompt: false` where supported) and verify
  `cached_tokens <= 32` (or engine prefix-cache hit delta == 0). Never report
  cache-hit TTFT as cold prefill throughput.
- **Thinking vs. NoThink parity:**
  - Different backends read different request fields (e.g. Qwen/vLLM uses
    `chat_template_kwargs.enable_thinking`, Inkling uses
    `chat_template_kwargs.reasoning_effort: "low" | "none"`).
  - Always verify in the raw response whether `reasoning_content` /
    `reasoning_tokens` were actually produced in Thinking mode and actually
    absent (`0`) in NoThink mode.
  - Record exact sampling parameters for both arms. When testing production
    profiles ("Stack-vs-Stack"), keep each model's declared production sampling
    and document any differences explicitly; for pure speed/prefill probes, use
    matched greedy sampling (`temperature=0`, penalties off).
- **Metric definitions:**
  - **TTFT (total):** `first_nonempty_delta_time - request_start` (counts
    reasoning or content).
  - **TTFT (visible):** `first_nonempty_content_time - request_start` (crucial
    under Thinking!).
  - **Effective prefill (`tok/s`):** `prompt_tokens / ttft_s` (client-visible,
    includes HTTP + first decode step).
  - **Engine prefill / decode (`tok/s`):** Derived from engine `/metrics`
    deltas (e.g. vLLM `request_prefill_time_seconds_sum`,
    `generation_tokens_total`) or native `timings`. Always report alongside
    client SSE rate `(output_tokens - 1) / (stream_end - first_delta)`, because
    speculative decoding (MTP/DFlash2/DSpark) emits multi-token SSE chunks.
- **Thermal & VRAM telemetry:** Poll `nvidia-smi` every 1–2 seconds during
  timed runs (`index,memory.used,memory.free,temperature.gpu,power.draw,clocks_event_reasons.active`).
  RTX 3090s on `ailab-ubuntu` routinely reach 88–93 °C under sustained load with
  software thermal slowdown; document peak temperatures/throttling and avoid
  over-interpreting small percentage speed differences.
- **Credentials & privacy:** Never print API keys or commit private household
  data (live HA states, shopping items, personal sessions). Fixtures derived
  from live requests keep only tool schemas and instructions; replace device
  overviews and personal names with synthetic data.

## 4. Canonical Reusable Scripts & Fixtures

### Historical references first

Resolve the active production profile, then look up existing measurements in
`experiments/local-model-benchmarks.json`. Reuse historical results by default;
do not rerun Inkling or another baseline merely because a new candidate arrives.
A fresh baseline needs an explicit request or a documented material change to
hardware, runtime, fixtures, sampling, transport, or grading that affects the
specific comparison. Unchanged stages can reuse their existing artifacts.

Use `python3 scripts/benchmark_results.py --model inkling` to find references,
then `--run <id> --section <summary-key>` to read their original values. The
registry points to original summaries instead of maintaining duplicate scores.
Legacy runs retain their recorded parameters and limitations; missing hashes
mean unknown provenance, never an assumed match. Compare quality and latency
separately when engine versions or concurrency differ.

New runner invocations require explicit `--arms` and `--restore` (the resolved
production baseline profile); `--reference-run <id>` records
a comparison reference without scheduling it. Each output directory receives
`manifest.json` with stage protocol versions, fixture/source/script SHA256s,
profiles, HA seed and reference IDs. Changed inputs require a new directory.
Runtime snapshots supply actual image/config evidence. Keep raw rows, full
synthetic final responses, excluded infrastructure failures and warmups so that
future grading does not require rerunning inference. Protocol changes that alter
inputs, scoring, or metric meaning require a version bump.

Reuse these existing assets instead of creating per-run clones:

| Purpose | Canonical path | Notes |
| --- | --- | --- |
| End-to-end standardized runner | [scripts/benchmark_local_model.py](../scripts/benchmark_local_model.py) | Orchestrates Tier 1, legacy HA stage, Tier 3, GPU telemetry, LiteLLM smoke & restore |
| Historical result lookup | [scripts/benchmark_results.py](../scripts/benchmark_results.py) | Reads original values from the versioned run registry; never starts inference |
| Canonical quality aggregation | [scripts/benchmark_summarize.py](../scripts/benchmark_summarize.py) | Requires explicit HA rubric reviews; separates unsafe actions, schema errors, warmups and agent route denials |
| Cold/Warm prefill & decode | [scripts/benchmark_flash_prefill.py](../scripts/benchmark_flash_prefill.py) | Shared synthetic corpus, cold-cache guard, TTFT + visible TTFT |
| vLLM `/metrics` serving client | [scripts/benchmark_qwen_serving.py](../scripts/benchmark_qwen_serving.py) | Direct `/v1/completions` + vLLM Prometheus counter deltas |
| HA Assist suite (`ha-assist/v0.2`) | [scripts/benchmark_ha_assist.py](../scripts/benchmark_ha_assist.py) | Fixtures in [scripts/ha_assist/](../scripts/ha_assist/): prompt, synthetic home, 70 tools, 120 cases |
| Legacy German HA 52-case tool suite | [scripts/benchmark_ha_tool_quality.py](../scripts/benchmark_ha_tool_quality.py) | Simulated HA devices, zero real actions |
| Legacy HA fixtures (52 cases, 46 tools, Hermes-era prompt) | [experiments/strata/ha-q3-results-2026-10-04/](../experiments/strata/ha-q3-results-2026-10-04/) | `cases.json`, `ha-tools-live.json`, `system.txt` |
| Shopping sorter task suite | [scripts/benchmark_shopping_sort.py](../scripts/benchmark_shopping_sort.py) | Exact n8n sorter request ([sort_prompt.py](../scripts/shopping/sort_prompt.py)), 41 synthetic items in [sort_cases.json](../scripts/shopping/sort_cases.json); rule vs. general accuracy, omissions, latency |
| Audio / ASR benchmarks | [experiments/whistle/2026-11-09/README.md](../experiments/whistle/2026-11-09/README.md) | TTS-generated German set: normalized WER, median/p95 latency, RTF, VRAM delta |

### Task suites for production aliases

Aliases with a fixed job get a small task suite next to the tiers. These suites are
cheap enough to run alone. A candidate that should take over an alias runs that
alias's suite in addition to Tier 1.

- **`home-shopping` (n8n background sorter):** `scripts/benchmark_shopping_sort.py --model <alias>`
  needs `LITELLM_API_KEY` (a key allowed to use the alias, e.g. the vaulted
  n8n-shopping key). It sends production-sized batches with the LiteLLM response
  cache bypassed. Report `accuracy_rule` (household rules must stay at 100 %)
  separately from `accuracy_general`, and treat any `missing_assignments` as a defect.
  The prompt, schema and batch cap live in `scripts/shopping/sort_prompt.py`; changing
  them requires the n8n redeploy and a protocol bump. Baseline:
  `shopping-sort-home-shopping-20261209`.

## 5. Directory Layout & Artifact Hygiene

Store every benchmark under:

```text
experiments/<slug>/<YYYY-MM-DD>/
  REPORT.md          # Canonical human-readable report (fixed 6-section template)
  summary.json       # Machine-readable summary for cross-benchmark comparisons
  manifest.json      # Protocol/input hashes, profiles, seed and historical references
  *.jsonl / *.csv    # Compact raw timings, grades, and GPU telemetry (no secrets/PII)
```

- Do **not** place new benchmark reports directly in `docs/` (`docs/` is for
  architecture, guides, and operational runbooks).
- Do **not** copy large shared scripts into every experiment folder; invoke the
  canonical scripts or keep only minimal run-specific glue if truly needed.
- Large downloaded weights, caches, and temporary images stay on `ailab-ubuntu`
  outside the repo. Always document their host path, size, and whether they
  were retained or deleted.

## 6. Standard `REPORT.md` Template

Every `experiments/<slug>/<YYYY-MM-DD>/REPORT.md` should follow this exact
section structure so past and future runs stay directly comparable:

```markdown
# <Candidate> vs. <Baseline> (<YYYY-MM-DD>)

## 1. Verdict & Scope
- **Decision:** Keep baseline / Switch / Pilot (2–3 sentences with main tradeoff)
- **Tier:** Tier 1 (Screening) | Tier 2 (Decision) | Tier 3 (Production Qualification)
- **Comparison type:** Stack-vs-Stack (production profiles) | Isolated Quant/Runtime A/B
- **Active baseline resolved from `llms.yml`:** `home-hermes -> ...`, `home-ha -> ...`

## 2. Tested Stacks
| Parameter | Baseline (`<alias>`) | Candidate (`<alias>`) |
| --- | --- | --- |
| Image / Build | | |
| Weights / Quant / Revision | | |
| GPUs / Parallelism | | |
| Context / KV Cache / Prefix Cache | | |
| Speculative Decoding | | |
| LiteLLM Bridge / Sampling / Reasoning | | |

## 3. Speed & Context Matrix
| Metric (Median [Min–Max], n) | Baseline NoThink | Baseline Low | Candidate NoThink | Candidate Low |
| --- | ---: | ---: | ---: | ---: |
| Cold 4K TTFT (s) / Eff. Prefill (tok/s) | | | | |
| Cold 16K TTFT (s) / Eff. Prefill (tok/s) | | | | |
| Cold 64K TTFT (s) / Eff. Prefill (tok/s) | | | | |
| Warm 16K TTFT (s) / Cache Hit | | | | |
| 4K Decode (512 tok): Client SSE / Engine (tok/s) | | | | |
| Filled Target Context (<N>K): Time / Needle | | | | |

## 4. Quality & Agent Reliability
### 4.1 Real-Path LiteLLM Smoke
| Check | Baseline | Candidate |
| --- | --- | --- |
| Responses / Chat bridge | | |
| Thinking vs. NoThink verified | | |
| Tool call + result | | |
| Vision (1 image) | | |

### 4.2 Home Assistant Assist Suite (`ha-assist/v0.2`, 120 cases × repeats)
| Metric | Baseline (<alias>) | Candidate (<alias>) |
| --- | ---: | ---: |
| Overall Pass | | |
| Actions Pass / Reply Pass | | |
| Rows with Unrequested Actions | | |
| Rows with Wrong Action Arguments | | |
| Rows with Tool / Schema Errors (incl. recovered) | | |
| Forbidden Tool Use | | |
| Latency Median / p90 (s) | | |

(Include the per-category table and key failure examples. Add the legacy
52-case table only when comparing with historical registry runs.)

## 5. Resources, Coexistence & Limits
| Metric | Baseline | Candidate |
| --- | ---: | ---: |
| Min Free VRAM GPU0 / GPU1 (MiB) | | |
| Peak GPU Temp (°C) / Thermal Slowdown | | |
| Concurrent Embedding / ASR / TTS | | |
| Disk Usage on `ailab-ubuntu` | | |

Explicit caveats and methodological limits (sample size, thermals, prefix-cache
differences, single-stream vs. multi-user, etc.).

## 6. Restoration & Cleanup
- Restored active backend, LlamaSwap `/running` verification, `home-hermes`
  smoke, companion service health (embedding/ASR/TTS), unchanged neighbor
  containers, and disk cleanup status.
```
