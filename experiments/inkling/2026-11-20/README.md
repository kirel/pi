# Inkling 2 Mini versus local Qwen: 20–21 November 2026

## Result and scope

Inkling UD-IQ4_XS on one RTX 3090 with Flash Attention was the fastest tested configuration for this small Hermes fixture. UD-Q4_K_XL on one 3090 delivered similar median task times to the current Qwen stack, with higher fidelity to the original weights than IQ4. UD-Q8_K_XL fits across both 3090s but was much slower with this backend. No quality improvement from the larger quants was demonstrated: every configuration passed the same two tasks, repeated three times. These are **two distinct tasks, not six independent quality tests**.

Keep Qwen as the production default pending broader real-use evaluation. For a later Inkling pilot, Q4_K_XL / single GPU 0 / Flash Attention / 64K is a viable tested choice; IQ4_XS provides more memory reserve and better measured latency. No service GPU placement was changed.

## Method

The installed `hermes-agent-supervisor:latest` image ran disposable Hermes processes with fresh state, local fixture files, no production session/history, and no fallback. Requests went directly through LlamaSwap, bypassing LiteLLM. The harness derives from `experiments/hyperqwen/2026-11-08/agent_bench.py`.

Tasks, each including a follow-up turn:

- Repair Python money rounding with Decimal / ROUND_HALF_UP, validate discount range, run four tests, then rerun and calculate the half-cent case.
- Locate and quote an exact ledger record, cite its line number, compare retention periods, then answer a follow-up using the same file.

Both used actual Hermes file/terminal tools. Tool names and argument schemas were checked; code was independently tested. Temperature 1, low reasoning, seeds, tools, prompts, and iteration/output limits were shared. Engine sampling defaults were not completely normalized: Inkling explicitly used top-p 1, top-k 0, min-p 0. Production Qwen's LiteLLM sampling projection was bypassed. Qwen retained its actual HyperQwen/DFlash2 backend; Inkling had no speculative decoding.

Each cell below is median elapsed seconds over three complete two-turn trials, including tool execution and agent overhead. Cache state was not fully standardized: Qwen was already serving, and initial Inkling prompts were cold. The first default Inkling trial also included the initial startup wait. Raw trial times are retained in `summary.json`; medians must not be read as rigorous cold-start or raw kernel comparisons. These fixtures do not establish performance on HA tools, real MCP, German conversation, vision, adversarial instructions, complex coding, or concurrent speech generation.

One Q4_K_XL context probe briefly overlapped the original retrieval run. Its original three retrieval times are excluded from the summary and replaced by a separate complete three-trial run, `inkling-q4xl-retrieval-clean-agent-raw.jsonl`.

## Results

| Configuration | Configured context | Code + follow-up | Retrieval + follow-up | Passed | Total tool calls |
|---|---:|---:|---:|---:|---:|
| Qwen3.8-27B AutoRound, HyperQwen/DFlash2, TP2 | 262,136 | 22.15 s | 10.87 s | 6/6 | 29 |
| Inkling IQ4_XS, default layer split, 2 GPUs | 32,768 | 49.56 s | 24.16 s | 6/6 | 17 |
| Inkling IQ4_XS, layer split 1:2, ubatch 64 | 65,536 | 74.55 s | 39.50 s | 6/6 | 18 |
| Inkling IQ4_XS, single GPU, FA on, ubatch 64 | 32,768 | 15.72 s | 8.63 s | 6/6 | 17 |
| Inkling Q8_K_XL, layer split 1:2, ubatch 64 | 65,536 | 71.97 s | 35.40 s | 6/6 | 16 |
| Inkling Q4_K_XL, single GPU, FA on, ubatch 64 | 65,536 | 20.19 s | 10.92 s | 6/6 | 19 |

All evaluated tool arguments were valid. Qwen had one output-limit warning during a trial that still passed. Q4_K_XL's clean retrieval times were 10.92, 47.31, and 10.39 seconds: a larger read/prefill made one run much slower. Higher quant precision did not remove that variability. Small sample size and different model-generated workflows prevent a general quality ranking.

## Quant sizes and memory

Live Qwen safetensor files total 15,791,777,864 bytes. Its config uses predominantly 4-bit weights, 8-bit embeddings, and unquantized exceptions. This is distinct from another configured Qwen GGUF profile.

| Inkling file | Bytes | SHA-256 |
|---|---:|---|
| UD-IQ4_XS | 15,733,755,232 | a861d21e7c6d7bc69d8cdcdfb9eb195fd37ef1cd2ab31499db61cd7d30d9b3a1 |
| UD-Q4_K_XL | 17,629,759,456 | e62d463c135ffe283df8d94b279a96ca145ac128b52ce854478613045bf4de15 |
| UD-Q8_K_XL | 22,867,451,616 | dfb04bf37bee457f98800989dedf93ec442ede8636dbea9433992f1e527e9a41 |

All downloaded hashes matched Hugging Face LFS metadata. IQ4 was selected for matching Qwen's size, not because it was the largest fitting quant. Q8_K_XL is the repository's full-precision reference relative to the original mixed NVFP4/MXFP8 weights; its name does not mean every original weight was simply converted to 8-bit.

Resident processes during testing: GPU 0 embedding ~974 MiB and ASR ~1,342 MiB; GPU 1 TTS ~3,288 MiB. GPU 2 remained reserved for its existing workloads. A single-GPU Inkling process still allocated ~256 MiB CUDA context on GPU 1 because both GPUs were visible; that is not weight splitting.

Observed free VRAM (MiB; snapshots unless otherwise noted):

| Configuration | GPU 0 free | GPU 1 free |
|---|---:|---:|
| Default IQ4 layer split, 32K, active benchmark | 1,236 | 17,832 |
| IQ4 layer split 1:2, 64K, active benchmark | 3,850 | 11,882 |
| IQ4 single GPU, 32K, after load | 5,304 | 20,572 |
| IQ4 single GPU, 64K, filled-context processing | 3,780 | 20,572 |
| IQ4 single GPU, 128K, filled-context processing | 940 | 20,572 |
| Q8 layer split 1:2, 64K, active benchmark | 3,494 | 5,854 |
| Q4_K_XL single GPU, 64K, minimum sampled reserve | 1,896 | 20,572 |

Speech models were resident, not deliberately stressed with simultaneous speech work. Thus 128K IQ4's <1 GiB reserve is a capacity demonstration, not a robust recommendation. Q4_K_XL 64K's ~1.85 GiB reserve also needs real concurrent-workload qualification before a production switch.

## Filled-context probes

A synthetic ledger followed by a requested final record was actually processed, not merely allocated. All three returned the correct route/checksum/retention:

- IQ4 single GPU / 64K: 58,042 input tokens, 139.98 s; 0 cached input tokens.
- IQ4 single GPU / 128K: 120,041 input tokens, 354.62 s; 0 cached input tokens.
- Q4_K_XL single GPU / 64K: 58,042 input tokens, 125.35 s; 8,204 cached input tokens. Its time is not a cold comparison with IQ4.

The marker is at the end, so these are capacity and execution checks, not a comprehensive long-context retrieval evaluation. Q8's configured 64K was exercised by Hermes tasks but not filled with a 58K probe. Qwen's 262,136 context was read from the live profile; this turn did not fill its entire context.

## Backend findings

Unsloth release `b12568-mix-8eebad4`; binary reports build 12568, commit `b9b9c0345`. It ran in the existing `kirelabs/llama-swap:cuda-b12211-swap274` image with its extracted libraries and working directory isolated under `/bench/runtime`.

- Default layer split placed Flash Attention on a different device from a looped layer. The backend disabled FA, failed an initial large compute allocation, then retried without pipeline parallelism and served successfully.
- `--split-mode tensor --fit off` failed: `LLAMA_SPLIT_MODE_TENSOR not implemented for architecture 'inkling2'`.
- `--split-mode row` failed: `device CUDA0 does not support split buffers`.
- Single-GPU mode with FA on avoids that path and was substantially faster.
- Useful tested launch parameters: `--jinja --parallel 1 --n-gpu-layers 99 --split-mode none --main-gpu 0 --fit off --flash-attn on --ubatch-size 64 --ctx-size 65536 --temp 1 --top-p 1 --top-k 0 --min-p 0` (Q4_K_XL).

The vLLM day-0 implementation supports TP and DSpark, but its Inkling quant configuration requires capability 90; the 3090 is capability 86. The article advertises Hopper/Blackwell/DGX Spark. No AWQ/GPTQ/AutoRound Inkling Mini repository was returned by targeted HF name searches. We did not pull or attempt to run that incompatible vLLM image, nor implement an Ampere port. A different quant alone does not establish support for the model-specific attention kernels.

## Files and restoration

`summary.json` and `comparison.html` contain the compact comparison; raw agent JSONL, context results, and GPU samples accompany them. Reproduction scripts are local fixtures, not production deployment configuration. Remote models/runtime and artifacts are retained at `/home/daniel/inkling-bench-20261120` on AI Lab (three model files total about 52.4 GiB). Original production configuration snapshots remain private there.

The temporary model was inserted into LlamaSwap's existing 3090 swap group. Config reloads also reloaded resident backends; no GPU placement, production model aliases, LiteLLM grants, or Hermes session configuration was changed. Restoration status and normal-path checks are recorded in `restoration.json`.

## Sources

- https://huggingface.co/unsloth/Inkling-2-Mini-GGUF
- https://unsloth.ai/docs/models/inkling-2-mini
- https://github.com/unslothai/llama.cpp/releases/tag/b12568-mix-8eebad4
- https://vllm.ai/blog/2026-11-20-inkling2-mini
- https://github.com/vllm-project/vllm/blob/main/vllm/models/inkling2/quant_config.py
