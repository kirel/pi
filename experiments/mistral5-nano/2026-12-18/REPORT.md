# Mistral 5 Nano Preview smoke on two RTX 3090s, 2026-12-18

## 1. Verdict & Scope

On-demand LlamaSwap profiles with the official IQ2_M and MXFP4 variants. Screening smoke with synthetic text, tool, vision and long-context probes. Production home-hermes, home-ha and home-shopping resolve to QEngine.

## 2. Tested Stacks

llama.cpp 3ea58b123c87a5a9f414fd9cd7476092655e6b8f, CUDA 12.8, layer split across the RTX 3090 pair, 16,384 context, one slot. The fitter targets 2,304 MiB free on each device and can place experts on the CPU. The BF16 vision projector is shared between both profiles. Speculative decoding was off. The final probes requested Low Reasoning, a budget of 128 reasoning tokens and seed 20261218.

## 3. Speed & Context Matrix

The text time includes cold model loading. The other timings are single fixture probes.

| Probe | IQ2_M | MXFP4 |
| --- | --- | --- |
| text | pass, 30.67 s | pass, 27.63 s |
| tools | pass, 3.70 s | pass, 6.20 s |
| vision | pass, 2.33 s | pass, 2.71 s |
| context | pass, 14520 input tokens, finish=length | pass, 14520 input tokens, finish=stop |
| companions | pass | pass |
| Free VRAM after load, MiB (GPU0 / GPU1) | 2378 / 2676 | 2876 / 2726 |
| Free VRAM after probes, MiB (GPU0 / GPU1) | 2336 / 2644 | 2832 / 2706 |

## 4. Quality & Agent Reliability

The tool is a synthetic status fixture. The vision probe is a generated two-colour PNG. The long-context probe counts the needle discovered in visible output and records the finish reason separately. Earlier IQ2_M requests exhausted their token budgets and one toy tool round-trip failed. The final tool probe uses the existing pump-pressure fixture. See the individual JSON results.

## 5. Resources, Coexistence & Limits

ASR, TTS and embedding were exercised from LlamaSwap with the candidate resident. VRAM figures in the table are snapshots. During MXFP4 the available host RAM reached a minimum of 31540 MiB. Swap traffic across the sample window was 55.6 MiB read and 345.4 MiB written. The startup log confirmed CPU tensor placement. The two GGUFs and projector consume 100.3 GB on disk. Artifact revision 5b23cecc099385045e5a93341377e3996b42a536. The three downloads were checked against the published SHA-256 hashes. GPU2 remained outside the candidate containers.

## 6. Restoration & Cleanup

QEngine and the companion models were warmed after each candidate. The final route and companion checks are in restore.json. The two profiles are registered on demand. The rollback snapshot and the downloaded artifacts are retained on AI Lab under /data/nemochonk-5b23cec.
