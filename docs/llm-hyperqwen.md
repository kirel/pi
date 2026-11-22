# HyperQwen Qwen backend

The public Qwen model ID remains stable for existing aliases, virtual-key grants and
clients. Its serving command and behavioral variants are owned by
[group_vars/all/llms.yml](../group_vars/all/llms.yml). The qualified image ID, source
revision, prepared-data path and metadata hashes are owned by
[inference defaults](../roles/llm_inference/defaults/main.yml).

HyperQwen is a patched vLLM stack. Its prepared quantized checkpoint differs from
the previous Frozenlock checkpoint. The migration evidence and original benchmark
are under [experiments/hyperqwen](../experiments/hyperqwen/).

## Targeted deployment

```bash
uv run ansible-playbook llm-hyperqwen.yml --check --limit ailab-ubuntu
uv run ansible-playbook llm-hyperqwen.yml --limit ailab-ubuntu
```

The targeted playbook validates the locally prepared image/model artifact and its
qualification receipt before changing service configuration. It reconciles only
the existing Qwen entry and its LiteLLM variants, preserving other models, routing,
credentials and permissions. It does not run the full inference/tools roles or
change the parent images. A second run must report `changed=0`.

The existing LlamaSwap file watcher reloads its managed models after the Qwen
command changes; embedding, ASR and TTS are briefly reloaded with their unchanged
images and GPU assignments. The local LiteLLM container is restarted only when
its Qwen route metadata changes. Hermes gateways are not restarted.

The qualified prepared weights, drafter, compilation cache, manifest and receipt
live below the owning HyperQwen data path. Serving has no dependency on the
benchmark directories. Missing artifacts or a different image/metadata hash stop
deployment; acquisition/build and qualification must precede any pin update. The
qualified local image is not published to a registry by this playbook.

## Compatibility and validation

Responses clients use LiteLLM's per-model `use_chat_completions_api` bridge. Direct
Responses tool streaming against the backend was not qualified; normal Chat
Completions and bridged Responses were tested. Thinking and NoThink are request
variants of the same process and retain reusable prefixes.

Vision uses the limits in the qualified upstream launch profile; these are not a
claim of arbitrary multiimage or OCR parity. Check the dated migration evidence
for the actual image/task matrix and observed shared OCR limitations. Likewise,
the configured number of slots is not a qualification of simultaneous maximum
context requests.

Require the expected live Docker image, model/drafter mounts and flags, normal
Hermes provider and HA frontend calls, structured output/streamed tool arguments,
real embedding/ASR/TTS responses and unchanged unrelated containers. Readiness
alone is insufficient. The migration scripts use synthetic fixtures and execute
no Home Assistant device actions.

## Rollback

The migration report records its private host rollback directory and scoped
rollback command. That helper restores only the owned Qwen command and gateway
bridge/context fields, retaining unrelated concurrent configuration. It then
reloads the related inference dependencies and checks the previous image/args.
The original vLLM image and Frozenlock cache remain available.

Runtime rollback does not change Ansible's desired state. Restore the migration's
owned source changes before deploying again; use the saved scoped diff and
pre-migration files, not a whole-file checkout that would discard unrelated work.
