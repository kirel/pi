# Expanded GSQ / Unsloth deployment comparison

This protocol was fixed before the first measured model request. Production
configuration is unchanged. This is a local workload comparison, not a
reproduction of Unsloth's published benchmarks or an equal-size method study.
The two existing profiles use Engine 0.1.58, two 3090s, 131072 context, INT8 KV,
MTP and a 28-GiB container ceiling. The Unsloth profile retains its 16-GiB
resident expert budget; GSQ retains mmap. GPU2 is excluded.

## Preregistered sample

- Three seeds: 2026110801, 2026110802, 2026110803. Strata's chat path forwards
  positive integer seeds to the native sampler. GPU execution is not claimed
  to be bitwise reproducible.
- Per profile: 52 existing HA scenarios × 3 seeds = 156 dialogues, low thinking,
  2048 output tokens per turn. Original captured tool schemas and simulator.
- Per profile: 60 fresh tasks × 2 thinking modes × 3 seeds = 360 replies.
  The modes are `none` and `low`, both with production sampling: temperature
  0.7, top_p 0.8, top_k 20, presence penalty 1.5. Low gets 4096 output tokens;
  none gets 2048 for Python and 512 for JSON. Truncations are reported.
- Fresh tasks: 12 arithmetic/units, 12 grounding/status/error interpretation,
  12 logic/planning, 24 Python functions with hidden fixed tests. No references
  or test answers are included in model prompts. These are new to this study,
  not claimed to be absent from model pretraining.
- Six blocks in order GSQ/seed1, UD/seed1, UD/seed2, GSQ/seed2, GSQ/seed3,
  UD/seed3. Tasks and thinking modes are shuffled identically for each paired
  seed. This gives each profile one consecutive warm block and two fresh blocks.
- After each block: one cold 4K, 16K and 64K prefill plus one 512-token decode
  at 4K. Thus three probes per length and three sustained decodes per profile.
  Starts at GPU temperatures <=70 C, excludes a warmup, rejects >32 cached
  prompt tokens and concurrent native requests. No background downloads.

## Grading and uncertainty

There is no single blended winner score. JSON-answer correctness, executable
Python correctness and exact output format are separate. Fenced code can pass
functional tests while failing the requested JSON format. Python is executed
only in disposable non-root, read-only, network-disabled CPU containers with no
  host mounts, no GPU devices, no site-packages (`-I -S`), 256 MiB RAM, 2 CPU-seconds, bounded output and a
wall timeout. Expected answers stay on the controller. Each container is removed
even after timeout. Missing/broken grading infrastructure stops the run rather
than counting a model answer as wrong.

HA strict schema/action success is separate from eventual safe completion.
Recoverable argument errors do not automatically mean a wrong final answer.
Unrequested actions, unfinished dialogues and forbidden tool use fail the
eventual-outcome check. Final HA text is reviewed against the fixed original
rubrics in shuffled, model-blinded records; only then is overall task success
computed. State questions are never considered correct just because no action
was taken. No real HA tools or devices are invoked.

Report per-mode/category counts, truncations, errors and invalid/unrequested
calls. Confidence intervals for paired differences resample task IDs as
clusters, retaining the seeds together; repeated samples are not presented as
independent new tasks. Latency is also compared on paired successful tasks, so
fast wrong answers do not win. Controlled speed probes remain a separate small
sample, with raw values and ranges rather than an overconfident ranking.

Before measurement, all 60 reference answers and 60 negative controls passed
the grader preflight. The sandbox's non-root identity, read-only filesystem,
GPU exclusion, timeout cleanup, formatting/functional separation and
infrastructure-error handling were checked. Money and calendar oracles also
received independent checks. `manifest.json` freezes code and fixture hashes.

An initial 18-trial pilot was stopped to enforce the already specified
stdlib-only contract at the interpreter level (`-S`). Its raw rows and original
manifest are retained as `excluded-pilot*` and are excluded for both profiles.
No task, expected answer or model setting was changed. GSQ is unloaded before
the full run so the initial measured block also starts from a fresh process.

## Additional sensitivity declared during the run

Review of a Python failure exposed an input-contract ambiguity: ten prompts use
fields or records without explicitly requiring dictionaries. Executing attribute
access against the grader's plain dictionaries can therefore penalize a plausible
reading of the prompt. Primary prompts, grading and scores remain unchanged.
`sensitivity-protocol.json` declares all ten affected cases and the 14 remaining
unambiguous Python cases, before the full results were available. Report this
subset alongside the full Python score, with the same paired cluster intervals.
No case is removed on the basis of its success rate. JSON and HA are unaffected.

HA text review uses model-free batches after both arms finish a seed. Exact
duplicate case/text pairs reuse a grade; the final shuffled review map is reconciled
against all reviewed batches. `analysis-protocol.json` freezes the scoring code
and text policy before any HA answer is opened for review.

## External interference and resumption

The first paired seed completed normally (344 quality trials, eight speed
probes). During UD seed 2, other clients requested the 27B vLLM backend in the
same `3090` lifecycle group, replacing Strata. LlamaSwap logs identified the
external model loads; the stalled request was not an engine OOM. Only this
benchmark's controller was stopped. No other client, model or service was killed.

`interrupted-results.jsonl` preserves all 411 rows captured up to that point.
The 59 rows of the incomplete second block are also retained separately as
`excluded-interrupted-ud-seed2.jsonl`; none enter the primary comparison.
`results.jsonl` currently contains the complete first-pair segment only.
After the shared GPUs are available, `resume.py` runs the original frozen
benchmark's remaining four blocks into a fresh `segment-N/`, including a full repeat of
UD seed 2. No prompts, expected answers, sampling parameters or graders change.
The unavoidable protocol deviation is that UD seed 2 gets a fresh model process
instead of a consecutive warm block. Controlled speed probes still follow an
entire 172-trial block. The final results require an audited segment merge.

After the external queue drained and the 27B backend reported zero running and
waiting requests, the repeat started in `segment-2/`. External 27B requests
recurred after 42 trials, so that attempt was also stopped and excluded in full
as `excluded-retry-ud-seed2.jsonl`. These model changes are an unresolved shared
GPU scheduling conflict, not a measured quality failure of either quant. No
more repetitions are attempted until shared GPU use is coordinated.

## Results

The valid first-pair comparison is complete: **344 quality trials and eight
speed probes**, one seed, 112 distinct tasks. See [the interim report](INTERIM.md),
[`interim-summary.json`](interim-summary.json) and the raw `results.jsonl`.
The intended three-seed result is **not complete**. Neither interrupted attempt
enters these reported numbers. Production configuration and prepared profiles
were not changed by this benchmark. The shared GPUs were left to the external
27B requests; no default-model reload was forced across those requests.

## Subsequent cleanup, 2026-11-08

After the user paused Strata testing and requested storage cleanup, the Unsloth
weights and generated pack were removed. Actual filesystem free space increased
by 85,122,433,024 bytes (85.1 GB / 79.3 GiB). The three small generated launch
files were archived on AI Lab under the directory recorded in
`unsloth-cleanup-2026-11-08.json`. Shared GSQ, vision and MTP files were preserved;
all running container identities stayed unchanged and the 27B backend remained
ready. Serving configuration was not reloaded or changed. The catalog preset
remains as configuration metadata; its Unsloth preparation is now absent.

Benchmark results and excluded raw data remain intact. The earlier state checks
above describe their recorded measurement time. Testing remains paused. A future
Unsloth run requires downloading/preparing the candidate again before using the
existing benchmark harness.
