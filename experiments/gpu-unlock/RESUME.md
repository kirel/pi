# COMPLETE — 2026-10-28

A/B/A2 complete; final HA/Hermes/vision/runtime checks passed. Unlock removed and normal boot verified. Temporary schedule DELETED. Do not repeat measurements. Final report: docs/gpu-unlock-benchmark-2026-10-28.md.

## Historical handoff state (superseded)
# Active gpu-unlock A/B test (user explicitly authorized 2026-10-28)

Temporary T3 schedule ID: `scheduled-task:command:mcp:4c0bc451-d983-4a03-ad2a-f8709df0b64c:schedule-task:gpu-unlock-ab-20261028-resume`
Next wake: 2026-10-28T08:56:44.566Z; interval 10 minutes, bound to this thread.
Disable on wake; re-enable only when waiting for another thread or before reboot;
delete after final verification. Guarded NORMAL rollback reboot being scheduled at 08:47 UTC.

Current phase: B COMPLETE; gpu-unlock packages purged, custom GRUB removed, grubenv empty, initramfs142/147 verified clean; original /etc/default/grub byte-identical to backup. NORMAL REBOOT pending via gpu-unlock-ab-rollback timer, then A2. B GEMM six rows and B Strata eight rows (two warmups + six samples) complete, session70099 exited0. Never repeat A or B. Unlock boot ID fa65624e-b0e4-47c4-bbbe-56ccc9022c48. NEXT AFTER NORMAL REBOOT: verify cmdline has no gpu_unlock.targets, no module/packages/test GRUB entry, driver590.48.01 and power250W; ready Strata+companions; run python3 experiments/gpu-unlock/run-gemm.py A2 then python3 -u experiments/gpu-unlock/benchmark.py A2 --reps1 (new exclusive A2-progress.log). Then final-clients.py, final-evidence.py, vision probe, summarize and final document; delete schedule. No further unlock boot is intended.
B measured GEMM +32 to47 percent; all six accuracy hashes match A. Strata B medians 4K846.240prefill/102.5decode,64K501.600prefill/99.5decode. Max sample temperature86C; no recorded SWthermal flag. IMPORTANT CONFOUND: A auto plan had7.8GiB available page cache /19.6GiB GPUexpertcache, B25.3GiB/19.8GiB, and different prefill ring. Plan extracts and full logs saved. Do not attribute raw A/B Strata gains solely to unlock. Compare A2 post-reboot normal state and document limits. final-clients.py/final-evidence.py adapt previous real route checks with IP SSH/endpoints and save to results/final-checks; not run yet.
Update this file before every reboot. This controller and T3 run on ailab-ubuntu,
so reboot kills the current turn. Use a temporary T3 schedule in THIS thread to
resume automatically, save its ID here, delete it when finished.

Repo: /home/daniel/code/pi. Preserve unrelated dirty tailscale changes.
SSH: daniel@192.168.50.10 (sudo works). .lan DNS is unavailable in controller.
NUC: root@192.168.50.5. Only the two 3090s (01:00.0 and 02:00.0), never GPU2.
Original kernel: 6.8.0-147-generic, NVIDIA590.48.01, 250W each, SecureBoot off.
Original boot command line has pci=realloc=off; GRUB_DEFAULT=0 and no saved env.

## Scripts and data
- `experiments/gpu-unlock/benchmark.py A|B|A2 [--reps N]`: Strata measurements,
  starts fresh backend, 4K/64K warmups then 3 reps4K/64K output1024 tokens.
  No parameter changes. Auto cooling<50 C; records1HzGPU telemetry. Uses old
  benchmark_update/speed.generate validators. Pinned engine0.1.47.
- `run-gemm.py B` (or A2): cached vLLM image, exactly two3090UUIDs, calls gemm.py.
  8192x8192 FP16/BF16/TF32, 5samples;512x512 CPUdouble reference/hash checks.
- `summarize.py` creates results-2026-10-28/summary.json.
- `results-2026-10-28/A-gemm.jsonl` complete, six correct rows. Baseline ~57-59
  FP16/BF16 TFLOPS and33TF32. It ran before Strata restart.
- `A-progress.log` + `A-strata.jsonl`: complete baseline. Never overwrite or
  repeat while still running. ps to check. Original session79812 COMPLETED with all8rows (2warmups+6samples).
- `before.json`: exact original image, configSHA, bootID, GPUs, kernel/source.
- /tmp/strata-022-{clients,evidence}.py from previous turn can be adapted to
  new result directory, IP endpoints and expected unchangedengine0.1.47 for
  final real HA checks; secrets stay within NUCproxy container.

## gpu-unlock build
- Source pinned 1fc6d628c49c7fba34ef3a2e7f758700d35ce890, version2.0.0.
- Host /home/daniel/gpu-unlock-ab-20261028 checkout at thatcommit.
- Build dependencies installed: debhelper,dh-dkms1:3.4.3-1ubuntu1,zstd.
  Existing DKMS version explicitly retained; NVIDIA driver untouched.
- Downloads >fewMiB TLS fail both hosts. Downloaded file on NUC by1MiBranges:
  `/tmp/gpu-unlock-NVIDIA-610.43.03.run` verified344190507bytes,
  CDN ETag/MD5 472539facc29545f537003d428ced91f,
  SHA256 e084451db730a6df29d3d74f655749c4d236e3c945f7d94b5205e84318fe2f90.
- /home/daniel/.cache/gpu-unlock/inputs onAI already contains kernel sourceXZ.
  AFTER baseline ends copy .run fromNUC toAI as
  NVIDIA-Linux-x86_64-610.43.03-no-compat32.run, verifySHA, `make deb` onAI.
  Do NOT run make install-deb (would unnecessarily upgrade DKMS).
  Install the two built .deb via sudo apt-get install; no targets means inert.
  Check module builds/current kernel, initramfs earlyhook+firmware.

## Planned boot and measurement sequence
1. Finish A baseline, build/installpackage, verify module before next step.
2. Copy current Ubuntu menuentry into new `/etc/grub.d/42_gpu_unlock_ab`,
   unique ID gpu-unlock-ab, append ONLY
   `gpu_unlock.targets=0000:01:00.0,0000:02:00.0` to linuxline.
   Keep normal/default entry untouched; update-grub; grub-script-check;
   grub-reboot gpu-unlock-ab for ONE boot. /tmp/gpu-unlock-grub-original-entry
   contains the current full menuentry, saved from /boot/grub/grub.cfg.
   Current normalentry is samekernel6.8.0-147; next normalboot disablesunlock.
3. Recheck empty Strata activity, WanGP list_queue,ComfyUI/queue, GPUutil0;
   warn user about short downtime. Create temporary10min T3wake schedule
   with instructions to readthis file and continue, saveitsID. Reboot with
   delayed systemd-run to let the current turn finish/report first.
4. After reboot, checkcmdline,journalctl gpu_unlock (bothcards unlocked),
   NVIDIA driver unchanged,noXid. Load Strata via
   http://192.168.50.10:9292/upstream/Qwen3.8-Flash-Next-IQ3_XXS-Strata/v1/status
   and waitready; companionservicesready. RunBgemm thenBStrata. Compare hashes,
   log errors; ifunlockfailed do not label B a validunlockedmeasurement.
5. Restore original boot, remove experimentalpackage/customGRUBentry,
   regenerateinitramfs/grub, arrange schedulerwake/reboot normally.
6. RunA2gemm andA2Strata --reps1 for driftcheck, realHA/Hermes,vision/health,
   unchangedconfigSHA and GPU2excluded. Summarize/documentactualresult in
   docs/gpu-unlock-benchmark-2026-10-28.md. Leaveoriginalboot/unlockdisabled.
7. Delete temporaryT3schedule; final concise resultwithmeasuredgains/limits.

WanGP readonly queue check was empty via MCP:
`docker exec -i wan2gp /opt/venv/bin/python -`, mcp.ClientSession and
streamablehttp_client('http://127.0.0.1:7860/mcp'), call_tool('wangp_session',
{'action':'list_queue','arguments':{}}). ComfyUI GET127.0.0.1:8188/queue inside
comfyui also empty. Check again beforeeveryreboot. No externalmessages allowed.

Scheduler handling: when a scheduled wake arrives, immediately disable that
schedule (`update_scheduled_task enabled=false`) to avoid repeat messages while
running the next arm. Re-enable it just before the rollback reboot. Delete it
after A2/final verification. Preserve this instruction in later state updates.

## Current additional state
A baseline medians: 4K258.326prefill/80.4decode;64K573.018prefill/80.5decode.
Firmware .run copied toAIcache and SHA256verified; make deb succeeded.
Install completed with --no-upgrade (only2newpackages,no otherupdates). DKMS built both6.8.0-142 and147; NVIDIA still590.48.01.
Original grub/default+grub.cfg+currentinitrd backed up in
`/var/backups/gpu-unlock-ab-20261028/` onAIhost.
Package build/install logs: /home/daniel/gpu-unlock-ab-20261028/{build,install}.log.

Before EVERY reboot check T3 active threads across all3projects via
`t3_project_list`, then `t3_thread_list statuses=[running,preparing,starting]`.
Ignore only currentthread ed10b8c2-6bd5-43ed-98cd-f29835a05bc6.
Previously active thread, now idle as of 08:09 UTC: eb37dfd0-10a9-48bc-b1e3-1749c8cd7d1e,
"Hermes-Impact beim Umzug minimieren" in projectpi.
Do NOT interrupt or send messages to it. Wait/schedule continuation untilidle.

`prepare-boot.py` is ready to run with sudo onAIhost afterinstallverified AND
otherthreadssettled. It adds/validatesone-offGRUBentry andselectsnextboot only.
`reboot-if-idle.py` is thefinalhostguard (Strata,ComfyUI,WanGP,GPUutil); run via
delayed systemd-run after checkingT3otherthreads. It reboots onlywhenidle.
