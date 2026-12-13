# QEngine 2.3.0 on two RTX 3090s, 2026-12-13

## 1. Verdict & Scope

Upgrade the production worker to 2.3.0 and the corrected KF4 weights. Keep MTP as its default. On the German 512-token workload DFlash2 improves no-thinking decode slightly and has a lower median in low reasoning. HA differs by one pass across 156 trials (three paired gains and two losses).

Tier 2 with concurrent voice/embedding stress and filled-context probes. Production uses low reasoning on home-ha and home-shopping and high on home-hermes. Quality runs use low on both arms.

## 2. Tested Stacks

Qwen4-35B-A3B KF4/DenseINT8 at `02884b13d6ffa79ce2959c2cc6650d4ac8f775fb`. QEngine 2.3.0-vision, PCIe TP2, GPU 0+1, 131072 context, three slots, FP8 KV, 4 GB KV archive, 3072 MB expert-cache margin per card, vision enabled. Base uses the MTP head. The DFlash2 arm enables adaptive drafting using RadixArk revision `162f0a55c9d0649a91eaf7d4514df15f6c5c95c8`. Dynamic expert placement may vary with card memory at startup.

## 3. Speed & Context Matrix

Medians across valid repetitions. Cache evidence is required for cold rows. Prefill and engine decode are QEngine timings. SSE decode measures client token delivery. Short QA answers give noisy decode rates.

| Arm | Stage | Reasoning | Target tokens | Valid of 3 | TTFT s | Engine prefill tok/s | Engine decode tok/s | SSE decode tok/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | cold | none | 4096 | 3 | 0.74 | 5739.1 | 455.59 | 283.38 |
| base | cold | low | 4096 | 3 | 0.73 | 5790.97 | 317.39 | 303.63 |
| base | cold | none | 16384 | 3 | 2.49 | 6682.73 | 379.69 | 244.49 |
| base | cold | low | 16384 | 3 | 2.61 | 6334.23 | 326.99 | 318.52 |
| base | cold | none | 65536 | 3 | 10.28 | 6422.49 | 301.08 | 114.9 |
| base | cold | low | 65536 | 3 | 10.36 | 6344.48 | 345.89 | 328.05 |
| base | warm | none | 16384 | 3 | 0.08 | 14.05 | 399.24 | 256.45 |
| base | warm | low | 16384 | 3 | 0.05 | 23.29 | 346.98 | 335.64 |
| base | decode | none | 4096 | 3 | 0.78 | 5477.35 | 180.26 | 179.33 |
| base | decode | low | 4096 | 3 | 0.74 | 5741.38 | 253.44 | 252.78 |
| dflash2 | cold | none | 4096 | 3 | 0.77 | 5495.37 | 417.04 | 262.42 |
| dflash2 | cold | low | 4096 | 3 | 0.74 | 5710.3 | 350.3 | 340.63 |
| dflash2 | cold | none | 16384 | 3 | 2.44 | 6815.01 | 381.6 | 242.82 |
| dflash2 | cold | low | 16384 | 3 | 2.44 | 6770.0 | 404.72 | 385.66 |
| dflash2 | cold | none | 65536 | 3 | 9.7 | 6811.43 | 313.82 | 195.2 |
| dflash2 | cold | low | 65536 | 3 | 9.73 | 6760.72 | 401.97 | 380.97 |
| dflash2 | warm | none | 16384 | 3 | 0.08 | 14.35 | 403.3 | 261.89 |
| dflash2 | warm | low | 16384 | 3 | 0.06 | 19.75 | 453.01 | 408.56 |
| dflash2 | decode | none | 4096 | 3 | 0.78 | 5515.44 | 182.67 | 182.2 |
| dflash2 | decode | low | 4096 | 3 | 0.74 | 5748.65 | 246.93 | 246.27 |

## 4. Quality & Agent Reliability

Assist uses simulated tools and three repetitions of each case. The Dec 9 Inkling and Dec 10 QEngine references used two. Inkling used its native sampling profile. Shopping uses three seeded passes over 41 items. Rates are fractions. Category details, request errors and individual cases are in the arm summaries and JSONL.

| Arm | HA n | Pass | Actions | Replies | Unrequested | Wrong args | Tool errors | Median s | p90 s | Shopping rules | General | Missing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Inkling low / Dec 9 | 104 | 0.9423 | 0.9519 | 0.9904 | 0 | 0 | 4 | 0.845 | 1.32 | 1.0 | 0.9167 | 0 |
| 2.1.0 / previous KF4 | 104 | 0.9615 | 0.9615 | 1.0 | 0 | 1 | 2 | 0.38 | 0.78 | 0.9841 | 0.9667 | 0 |
| base | 156 | 0.9615 | 0.9615 | 0.9936 | 1 | 1 | 1 | 0.435 | 0.76 | 1.0 | 0.9167 | 0 |
| dflash2 | 156 | 0.9679 | 0.9679 | 1.0 | 0 | 0 | 2 | 0.45 | 0.79 | 1.0 | 0.95 | 0 |

All five gateway checks passed for both arms (Responses bridge, low reasoning, no reasoning, tool-call round trip and synthetic vision).

## 5. Resources, Coexistence & Limits

| Arm | GPU | Minimum free MiB | Peak °C | Thermal slowdown observed |
| --- | --- | --- | --- | --- |
| base | 0 | 8516 | 91 | True |
| base | 1 | 6862 | 92 | True |
| dflash2 | 0 | 8090 | 90 | True |
| dflash2 | 1 | 7090 | 92 | True |

Both arms retrieved the 64K needle while TTS, ASR and embedding overlapped, and retrieved the ~118K needle. In this single concurrent probe, TTS took 0.81 s with MTP and 3.71 s with DFlash2, ASR took 0.25 s and 0.24 s, and embedding took 0.021 s and 0.023 s. This sample measures coexistence and does not establish a typical TTS latency. Thermal slowdown occurred on both cards. Tests followed one sequential order. The production MTP smoke uses the homeassistant-assist key; the default harness first got five HTTP 403 responses using a Hermes key for other routes. The DFlash2 gateway smoke uses a temporary loopback LiteLLM on the production gateway image. The public household aliases always selected MTP. The saved start-up log confirms adaptive DFlash2 loaded on both cards; per-request draft counters combine draft sources. HA base case d11, repetition 0, changed the simulated kitchen ceiling light without a request. No real device was contacted.

## 6. Restoration & Cleanup

Final checks are recorded in restore.json. The production variant uses the original MTP setting. The candidate used a temporary entry in the existing 3090 swap group. The old image and checkpoint are retained for rollback. New weights and drafter occupy 45 GiB apparent on the AI Lab host under `/data/qengine-qwen4-02884b1/model`, with unchanged checkpoint files hard-linked to the previous revision.
