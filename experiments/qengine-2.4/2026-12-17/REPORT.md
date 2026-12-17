# QEngine 2.4.0 vs. 2.3.0 on two RTX 3090s

## 1. Verdict & Scope

Production engine upgrade with Tier 2 Assist qualification, shopping fixtures, and concurrent companion and filled-context probes. The historical reference is the December 13 MTP arm. Version 2.4.0 stays active as requested. The single-stream Low Reasoning benchmark shows lower decode throughput and an earlier first visible token.

## 2. Tested Stacks

Both runs use KF4/DenseINT8 revision `02884b1`, PCIe TP2 on GPU 0+1, 131072 context, three slots, FP8 KV, 4 GB KV archive, MTP and vision. Version 2.4.0 uses its new recurrent-state and thinking-budget defaults.

## 3. Speed & Context Matrix

| Stage | Valid old/new | TTFT old/new (s) | Prefill old/new (tok/s) | Engine decode old/new (tok/s) | SSE decode old/new (tok/s) |
| --- | --- | --- | --- | --- | --- |
| cold/none/4096 | 3 / 3 | 0.74 / 0.75 | 5739.1 / 5673.61 | 455.59 / 442.86 | 283.38 / 274.25 |
| cold/low/4096 | 3 / 3 | 0.73 / 0.73 | 5790.97 / 5782.44 | 317.39 / 359.69 | 303.63 / 349.21 |
| cold/none/16384 | 3 / 3 | 2.49 / 2.55 | 6682.73 / 6506.13 | 379.69 / 371.74 | 244.49 / 234.02 |
| cold/low/16384 | 3 / 3 | 2.61 / 2.66 | 6334.23 / 6232.82 | 326.99 / 329.91 | 318.52 / 321.45 |
| cold/none/65536 | 3 / 3 | 10.28 / 10.22 | 6422.49 / 6461.41 | 301.08 / 296.22 | 114.9 / 190.87 |
| cold/low/65536 | 3 / 3 | 10.36 / 10.18 | 6344.48 / 6454.89 | 345.89 / 300.04 | 328.05 / 287.01 |
| warm/none/16384 | 3 / 3 | 0.08 / 0.05 | 14.05 / 26.61 | 399.24 / 392.99 | 256.45 / 252.67 |
| warm/low/16384 | 3 / 3 | 0.05 / 0.05 | 23.29 / 27.02 | 346.98 / 349.81 | 335.64 / 334.02 |
| decode/none/4096 | 3 / 3 | 0.78 / 0.8 | 5477.35 / 5372.21 | 180.26 / 179.67 | 179.33 / 179.24 |
| decode/low/4096 | 3 / 3 | 0.74 / 0.74 | 5741.38 / 5747.42 | 253.44 / 219.03 | 252.78 / 218.48 |
| needle_concurrent/low/64000 | 1 / 1 | 9.99 / 10.05 | 6452.11 / 6411.83 | 305.35 / 308.2 | 287.51 / 290.43 |
| needle_120k/low/118000 | 1 / 1 | 18.15 / 18.32 | 6544.99 / 6485.37 | 328.79 / 297.05 | 274.6 / 249.3 |


## 4. Quality & Agent Reliability

| Version | HA rows | Pass | Unrequested | Wrong args | Tool errors | Median s | p90 s | Shopping rules | General | Missing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2.3.0 | 156 | 96.15% | 1 | 1 | 1 | 0.435 | 0.76 | 100.00% | 91.67% | 0 |
| 2.4.0 | 156 | 94.87% | 1 | 2 | 4 | 0.415 | 0.84 | 98.41% | 93.33% | 0 |

Responses, Low and NoThink, simulated tool roundtrip and synthetic vision passed via production LiteLLM. HA and shopping used the same fixtures, seed and sampling as the historical arm. HA case d11, repetition 0, repeated the unrequested synthetic kitchen light change. Shopping case r10, repetition 1, returned an empty category for spinach.

## 5. Resources, Coexistence & Limits

{'0': {'min_free_mib': 8522, 'peak_C': 90, 'thermal': True}, '1': {'min_free_mib': 6886, 'peak_C': 92, 'thermal': True}}

Both context probes found the exact needle, including the 64K run while TTS, ASR and embedding overlapped. Both GPUs throttled and the reference ran on a different day. LlamaSwap recorded no non-fixture QEngine requests during the benchmark stages. The first arrived during the final gateway checks.

## 6. Restoration & Cleanup

The production aliases point to the verified upgraded worker. The former image and live configuration snapshot remain available for rollback. Existing weights and cache are used in place.
