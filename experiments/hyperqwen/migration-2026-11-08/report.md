# HyperQwen migration: completed

The Qwen backend is now **HyperQwen Long + the LiteLLM Responses-to-Chat bridge**.
The public model ID and all home aliases, credentials and permission grants remain
unchanged. No commit or push was made.

## Qualification

- Prepared image `sha256:e0062715fd48ecee73c9155d9e9c0c5eabce0e257d4dce287b0f22de6023b76d`,
  production tag `kirelabs/hyperqwen:6ab9bd0`; HyperQwen source
  `6ab9bd05cb84b538a6595d634f3e337ac8a80856`. Same model/drafter artifacts and
  Long/DFlash2 settings as the completed benchmark.
- **18/18 additional checks passed**: ordinary-font OCR and left/right colors
  through Chat and bridged Responses; JSON schema and HA-shaped tool plans,
  three repeats with and without thinking. These tool plans were not executed
  against devices.
- Paired baseline ordinary-font vision: **3/3 passed**. Both baseline and candidate
  failed the same two of three pixel-font images. The initial candidate suite
  therefore recorded 14/18; those raw failures are retained rather than hidden.
  This is a shared OCR limitation, not proof of universal vision/quantization parity.
- Previous native benchmark: baseline and Long/bridge **18/18 real tool tasks** each.

## Deployment and persistence

Applied only `llm-hyperqwen.yml --limit ailab-ubuntu`, after a clean check run and
idle-backend check. The first apply completed without failures. The second apply
reported **changed=0, failed=0**. A fresh private snapshot and independent stale-
heartbeat rollback protected the operation; automatic rollback was deactivated
only after acceptance. Manual rollback remains available.

Owning sources: `group_vars/all/llms.yml`, inference defaults, artifact validation
in `roles/llm_inference/tasks/hyperqwen.yml`, scoped reconciliation in
`roles/llm_inference/files/reconcile-qwen.py`. The existing gateway template already
supports the bridge and was not changed. Preexisting unrelated working-tree edits
were preserved. The two reconciliation unit tests and scoped rollback preservation
self-check passed.

The current backend is TP2 on GPUs0/1, DFlash2 with seven draft tokens, INT8 KV,
5.5 GiB KV per GPU, three slots, GPU vision enabled and the existing 250-W limits.
Live maximum context: **262136**; live KV pool: **312859 tokens**. Full maximum-
context concurrency was not newly qualified. Vision remains limited to one image
and the upstream profile's 2048-image-token budget.

Weights/drafter/cache live under `/home/daniel/config/llama-swap/hyperqwen` and were
verified independent of benchmark paths. The receipt and owning manifest pin the
image and model metadata. Serving does not download or build at startup. The
original stock vLLM image and Frozenlock cached checkpoint remain available.

## Actual production verification

**7/7 normal-client checks passed**:

- `home-ha` and `home-smart` strict JSON using the existing HA credential against
  the current gateway.
- Three ordinary-font OCR/color cases via `home-vision`.
- Streamed `home-ha` tool-name/argument assembly with a synthetic action plan.
- The actual preferred HA provider at `http://ailab-ubuntu.lan:8642/v1`, through
  Hermes Local, answered `MIGRATION_READY` in an isolated test session. Its stored
  runtime was `home-hermes`; that session recorded **zero tool calls**.

The normal Hermes provider's bridged Responses route was separately verified;
a fresh call increased the actual backend prompt-token counter by 44. Both live
LiteLLM model entries report bridge=true and the new context limit.

Real embedding returned 1024 dimensions; TTS generated a local 40282-byte WAV
buffer; ASR accepted one second of synthetic silence and returned JSON. No audio
was played/sent to a device. No device action, external message or main-session
mutation was performed.

LlamaSwap's watched config reload briefly reloaded embedding/ASR/TTS. ASR/TTS and
LiteLLM kept their original images and GPU assignments. All other containers,
including Hermes gateways and the LlamaSwap parent container, retained their IDs,
images, start times and restart counts. Other manager/gateway configuration was
verified semantically unchanged. GPU2 remained 671 MiB/180 W and unused by inference;
the 3090s remained 250 W, with about 18038/18963 MiB occupied after real audio tests.
No driver, P2P or firmware change.

**Preexisting HA caveat:** the older direct `local_openai` entry still stores
`http://192.168.50.5:4000/v1`, which was unreachable before migration. Its credential
works against `https://litellm.kirelabs.org/v1`; those model contract checks used
that current endpoint without editing the HA entry. The preferred HA pipeline is
Hermes Local and was tested at its actual configured endpoint. No unrelated HA
integration configuration was changed.

## Artifacts and rollback

Controller artifacts: `/home/daniel/code/pi/experiments/hyperqwen/migration-2026-11-08`.
Private host rollback/state: `/home/daniel/benchmarks/hyperqwen-migration-20261108`
on `ailab-ubuntu`, mode 0700. Private full inspections and credential-bearing
configuration backups remain only on that host.

Manual runtime rollback:

```bash
ssh daniel@192.168.50.10 sudo -n python3 \
  /home/daniel/benchmarks/hyperqwen-migration-20261108/rollback.py
```

This also briefly reloads the related inference dependencies. Restore only this
migration's owned declarative changes before a later Ansible deployment; the
scoped `own-changes.diff` and `*.before` files retain the pre-migration work.

Evidence: `qualification-standard-results.json`, `qualification-pixel-font-results.json`,
`baseline-vision-paired.json`, `baseline-pixel-font-results.json`,
`normal-client-results.json`, `ha-frontend-session-proof.json`,
`gateway-runtime-info.jsonl`, `production-verification.json`, `final-backend-proof.json`,
`cleanup-verification.json`, `ansible-check.log`, `ansible-apply.log`,
`ansible-idempotence.log`, `accepted.json`. Temporary model aliases and key count
are both zero. Automatic watchdogs and proxy helper scripts are removed/deactivated.
