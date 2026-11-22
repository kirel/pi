# Strata update and Dynamic v3.1 comparison, 2026-11-07

This directory records this run, not current configuration defaults.
Image ownership is in `roles/llm_inference/defaults/main.yml`; serving profiles
and default aliases are in `group_vars/all/llms.yml`.

## Update

The installed official image was upgraded from Strata 0.2.7 / Engine 0.1.52
to Strata 0.2.12 / Engine 0.1.58, CUDA 13. The new image was pulled before
interrupting serving and verified as
`sha256:c3a853420670f4c0f5a948c2d9e9904af4cedf52b11bc8cf167602dc5c578bcc`.
Only `setup.yml --tags strata-test --limit ailab-ubuntu` was deployed.
The LlamaSwap handler also restarts its managed ASR/TTS backends.

The old image is retained on AI Lab as `local/strata:rollback-20261107`.
Pre-update LlamaSwap config and launcher are backed up in
`/home/daniel/config/llama-swap/strata-update-20261107/` on that host.
The previous digest is recorded in `images.json`; rollback disables the added
Unsloth comparison profile, restores the owning image variable and deploys the
same scoped playbook, followed by a GSQ completion check. A full rollback was
not executed during this run.

## Comparison scope

Both arms use Engine 0.1.58, the original Qwen3.8-Flash-Next model, both
3090s, automatic layer split, 131072 context, INT8 KV, GPU vision, MTP,
and the existing 28-GiB memory/swap ceiling. GPU2 is excluded.

The candidate is Unsloth `UD-IQ3_XXS`, the smallest Q3 in Dynamic v3.1,
revision `d96201194f103c906994f283f504209dc8d2a10c`. Strata verifies the
published file sizes and SHA-256 values. It is a larger file than the
GSQ-RCO `IQ3_XXS` baseline, so this is a deployment comparison, not a
same-size demonstration that one quantization algorithm is superior.
Its prepared profile uses a 16-GiB resident expert budget to leave room
inside the existing container limit. The baseline retains mmap experts.

Preparation used the official image's bundled Python and `setup.py` with
`STRATA_CONTROL_INSTALL=1`, `--family unsloth --model UD-IQ3_XXS`, the
shared data directory, `--context 131072 --kv int8 --vision gpu`,
`--gpus 0,1 --layer-split auto --vram-reserve-mib 4608`,
`--resident-budget-gib 16 --yes --setup --no-start`.
The generated `/data/install/strata-unsloth-ud-iq3_xxs.json` was copied to
`/data/config/strata-unsloth-ud-iq3_xxs.json`, where the existing launcher
expects prepared profiles. The model data and pack already live under `/data`.
The Unsloth profile stores GPU vision in its base JSON file; it does not
use the baseline launcher's legacy `-vision-gpu.json` filename suffix.

## Method

- `benchmark_ha_tool_quality.py`: 52 fixed simulated HA dialogues, seed
  20261107, reasoning low, 2048 output tokens per turn, production sampling.
  The automated grade checks action outcomes and schema violations; it
  is not a complete semantic grade of every spoken answer. No real tools run.
- `evaluate_flash_quality.py`: the existing 78-case fixture, with its greedy
  and production-sampling variants, thinking disabled. Six free-text rows
  have a manual rubric and are excluded from automated accuracy.
- Long retrieval: three placements at 16K, one at 64K and one near 128K.
  The GSQ run was stopped during the next 64K request after selecting this
  bounded set, before any Unsloth results were available. That incomplete
  request is not scored. Its selected 128K case is in a separate JSONL file.
  `run-general.py` reproduces the same five long cases for the candidate.
- `run-speed.py`: shared synthetic corpus; two cold 4K and 16K probes, one
  cold 64K probe, two 512-token German prose decodes at 4K, and an excluded
  warmup. Each run starts at GPU temperatures no higher than 70 C, checks
  the native request count, and rejects more than 32 reused prompt tokens.
  Downloads are paused or finished during speed measurements.
- `run-cache.py`: a 4K conversation, a separate short auxiliary conversation,
  then the same 4K input again. The final request must reuse at least 4096
  tokens. This checks the native conversation-parking path, not just its flags.

These are small local probes, not independent benchmark replication or
an evaluation of real code generation, simultaneous users, or all 128K
retrieval positions. Long quality-probe timings include background download
load and must not be used as a speed comparison.

## Results and final state

The cache probe returned zero reused tokens for both profiles after the auxiliary
request. On GSQ the engine explicitly skipped parking: its existing 6144-MiB
free-memory floor plus a 226-286-MiB snapshot exceeded the cgroup's 2.3-2.6 GiB
available memory. The cache flags are configured, but usable cross-conversation
parking is not established under these limits. The reserve was left unchanged;
this observation is not evidence of a quantization-quality difference or proof
that this behavior was introduced by the update.

The general input hashes match for all 153 paired replies (147 automatically
graded replies plus six manual-rubric replies).

| Probe | GSQ-RCO IQ3_XXS | Unsloth UD-IQ3_XXS v3.1 |
| --- | ---: | ---: |
| General automatic checks, no thinking | 112 / 147 | 109 / 147 |
| Strict HA action/schema checks, low thinking | 49 / 52 | 48 / 52 |
| Selected long retrieval positions | 5 / 5 | 5 / 5 |
| HA dialogue median, quality run | 2.68 s | 6.17 s |
| HA generated tokens, all turns | 11,801 | 9,917 |

The HA strict grade rejects any invalid tool arguments, even when a later turn
recovers. Unsloth's four failures are `other-0`, `state-5`, `state-6` and
`state-8`; all recover to sensible final answers. GSQ fails `state-5`, `state-6`
and `clarify-2`. Its first two answers confuse windows with covers, and the
vague comfort request triggers unrequested actions in the simulator. Unsloth
answers the window cases correctly and asks which room for the comfort request.
Those semantic improvements matter despite its lower strict aggregate score.

Both profiles reuse about 98% of the HA series' input tokens through the normal
prefix cache. Across the recorded HA turns native decode is about 108 tok/s for
GSQ and 46 tok/s for Unsloth. This workload-specific observation is distinct from
the separately controlled cold-prefill and sustained-prose probes.

The six free-text rubric rows are excluded from the automatic score. Neither
profile consistently follows every instruction: both omit the requested German
explanation after the code fix, and both mishandle the distinction between
different backup runs in the contradiction prompt. These probes do not show a
general intelligence winner, and the small score differences are not a
statistical superiority claim.

## Controlled speed and functional checks

| Probe | GSQ-RCO IQ3_XXS | Unsloth UD-IQ3_XXS v3.1 |
| --- | ---: | ---: |
| 4K cold prompt, median TTFT (2 runs) | 14.70 s | 16.05 s |
| 16K cold prompt, median TTFT (2 runs) | 30.29 s | 37.22 s |
| 64K cold prompt, TTFT (1 run) | 112.70 s | 95.10 s |
| Sustained 512-token output at 4K, median (2 runs) | 69.0 tok/s | 35.3 tok/s |
| Sustained output range | 53.8-84.2 tok/s | 29.0-41.5 tok/s |
| Shapes and OCR | 2 / 2 | 2 / 2 |

These are client-observed timings after the model is loaded. "Cold" means a
fresh prompt prefix, not container startup. Unsloth's one 64K probe has 15.6%
lower TTFT, while its sustained output is about half as fast. The sample counts
are small. HA MTP acceptance is similar (70.8% / 71.0%), and both HA input-cache
fractions are about 98%; these counters do not isolate the cause of the slower
decode. Quant formats, expert-cache placement and RAM policy differ.

I would retain GSQ as the default for this HA/local-Hermes deployment under the
current limits. The new Unsloth profile is viable and sometimes gives better
answers, but this run shows no broad quality gain to offset slower short
dialogs and generation. Long-input workloads may benefit from its 64K prefill
behavior; it remains available as a separate profile. This conclusion applies
to this Strata configuration, not Unsloth v3.1 on other engines or hardware.

## Final state

GSQ-RCO `IQ3_XXS` is loaded again on Engine 0.1.58, and the default aliases are
unchanged. A real LlamaSwap completion returned `42`; the normal HTTPS health
endpoint reports the expected loaded model and 131072 context. Embedding
returned 1024 finite dimensions. TTS produced a valid WAV, and ASR transcribed
that WAV as the expected German test sentence. Both quantizations completed
their selected near-128K probes without OOM.

The original four prepared GSQ profile files remain byte-identical. Container
identities outside Strata and its LlamaSwap-managed ASR/TTS backends are
preserved. Both LLM profiles select only the two 3090 UUIDs. The scoped Ansible
check finished with `changed=0`, `failed=0`. No client model grants or gateway
defaults were changed; the comparison profile is registered in LlamaSwap.

Raw evidence: `summary.json`, `final-verification.json`, `ansible-idempotence.log`,
`*-general.jsonl`, `*-ha-low.jsonl`, `*-speed.jsonl`, `*-vision.json`, `*-cache.json`
and the runtime/state snapshots in this directory. `prepare.log` and
`model-sha256-markers.txt` record the model acquisition. `summarize.py` verifies
paired input hashes, counts and cold-prompt conditions before producing the
summary. The unresolved auxiliary-conversation cache limitation is described
above; its flags alone must not be taken as proof of working parking.
