# gpu-unlock A/B experiment, 2026-10-28

User authorized the A/B test including the required host reboot. No permanent
unlock deployment is intended: finish with the original boot configuration.
Only RTX 3090 PCI functions `0000:01:00.0,0000:02:00.0` may be unlocked.
GPU2 (RTX 5060 Ti) is excluded from every benchmark.

## Measurement

- Existing Strata 0.2.2 / engine 0.1.47, official digest unchanged.
- 250 W per 3090, existing IQ3_XXS layer split, mmap, context and cache settings.
- `benchmark.py A` / `B`: fresh backend, identical 4K + 64K warmups, then
  three 4K/64K samples with identical corpus/seeds and 1024 output tokens.
  Cool below 50 C before each sample. Native cache and concurrent-request
  checks invalidate contaminated samples. CSV captures temperatures, clocks,
  power and thermal slowdown once per second.
- `gemm.py`: five CUDA-event timing samples per GPU/dtype, 8192-square GEMM,
  FP16/BF16 with reduced-precision accumulation disabled and TF32. Checks
  against independent CPU float64 references and saves hashes.
- After B, boot without unlock and repeat A2 (at least one pair) to detect drift.
- These are real homelab workload measurements, not fixed-clock lab results.

Pinned gpu-unlock source: `1fc6d628c49c7fba34ef3a2e7f758700d35ce890` (2.0.0).
Source checkout on host: `/home/daniel/gpu-unlock-ab-20261028`.
Results: `results-2026-10-28/`.

This T3 controller runs on the host being rebooted. Before reboot, save the
exact state to `RESUME.md` and arrange a temporary scheduler wakeup in this
thread; delete that scheduler task after final verification. Never blindly
repeat a completed measurement or duplicate a running process.

The firmware installer download repeatedly failed TLS reads with both curl and
Python on two hosts. A range download on the NUC completed with exact
Content-Range/length checks, followed by verification against the CDN ETag/MD5
`472539facc29545f537003d428ced91f`. SHA256:
`e084451db730a6df29d3d74f655749c4d236e3c945f7d94b5205e84318fe2f90`.
The installer is only parsed for firmware; it is never executed or used to
replace the installed NVIDIA driver.
