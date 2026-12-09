# Local/Remote route audit — 2026-12-09

## Scope and evidence boundary

Read current Docker profiles for multipurpose, Sabine, Anna, Marian, Nele and
AI-Lab Local, plus the Hetzner bare-metal default profile. Probes used their
existing credentials inside each runtime; no credential values or conversation
content were recorded. Chat probes used `/v1/responses`, `disable_fallbacks:true`
and a synthetic prompt (32 output tokens). `incomplete` below means the small
output budget was reached, not a routing failure. MCP probes initialize the
configured connections; they do not prove every downstream tool works.

## Intended routing (owner clarification)

OpenAI image generation (`gpt-image-*`, including `-cpa` aliases) belongs on
Remote LiteLLM through CPA. Its Remote URL is intentional and must not be changed
to Local as part of this audit. WanGP and ComfyUI, as well as local inference and
`home-*` speech/model aliases, belong on the local gateway. This distinction is
about backend ownership, not a new permission grant.

## Fixed

Speech-only rollout uses the existing role task:

```sh
uv run ansible-playbook setup.yml --tags hermes-speech --limit hetzner,ailab_ubuntus --list-tasks
uv run ansible-playbook setup.yml --tags hermes-speech --limit hetzner,ailab_ubuntus --check --diff
uv run ansible-playbook setup.yml --tags hermes-speech --limit hetzner,ailab_ubuntus
```

The tag selects environment/agent-map preparation and the existing config-override
task. It changes only `stt.openai.base_url` and `tts.openai.base_url`, skips retired
agents, supports a real read-only check, and does not notify a restart handler.
The broader `hermes-config` tag retains its full-config/restart behavior.

Docker STT/TTS defaults inherited `hermes_litellm_base_url`, which Hetzner sets
to Remote. Remote has no `home-*` speech routes. Speech now has its own local
base in `group_vars/all/hermes_routing.yml:5`, used by
`roles/hermes_docker/defaults/main.yml` for both config sections and the STT
environment default. Only Hausfee still needed a live config change at apply;
the other five Docker profiles were already local. No speech-related restart.

Each of the six Docker runtimes returned TTS HTTP 200 (valid WAV, 124764 bytes)
and ASR HTTP 200 with the expected synthetic phrase. Requests used the configured
URLs and each runtime's own voice key, with fallbacks disabled. Bare-metal
speech URLs were already local (no new audio test there).

## OK within measured scope

- Five cloud Docker profiles: default/delegation `gpt-6.2-sol-cpa` through Remote.
  Every default inference returned 200/completed. All GLM fallback probes returned
  200 (some token-budget incomplete). Grok returned 200 for Hausfee and Anna.
- Bare metal: default and `claude-opus-5-5`, `glm-5.3`,
  `glm-5.3-flash-openrouter` fallback probes returned 200. No model selection changed.
- Local Hermes: `home-hermes` through Local returned 200/incomplete. Its additional
  cloud provider points to Remote. Delegation has no independent model override.
- All inspected auxiliary providers are `auto` with no independent explicit
  model/base override; they inherit the selected provider. This checks default
  profiles, not every retained session's cached provider snapshot.
- All seven runtimes' configured LiteLLM MCP connections initialized with 200.
  Local Hermes selects `home_assistant,mealie` locally and shopping/web/maps
  remotely; cloud agents retain appropriate local Mealie/HA/media connections.
- Docker image generation uses `gpt-image-2.6-sunburst` on Remote. The model appears
  in the client-authorized Remote catalog. Hausfee config line 741 is in
  `image_gen.openai` (section starts at 738), so this remaining Remote URL is
  intentional. No paid image-generation smoke was performed.
- `/v1/models` and `/model/info` returned 200 on both gateways for each Docker
  identity. `/key/info` returned 403 with those restricted client keys; this was
  not bypassed. The owning read-only `access-policy.yml --check --limit
  litellm_local,dashserv` independently compared managed keys/teams and reported
  **zero changes/deletions on both gateways**. This verifies declared policy
  consistency, not all unconfigured possible operations.
- Cron metadata: Local's explicit cloud job uses `gpt-6.1-sol-cpa` with its Remote
  provider; bare-metal explicit jobs use `gpt-6.2-sol-cpa` with Remote. Other
  inspected jobs have no model/provider override and inherit the profile.
  No jobs were executed and no job prompts were read/output.
- Home Assistant: its LiteLLM `local_openai` entry uses Local; own-key catalog
  contains `home-ha`, and a real `/chat/completions` request with fallbacks disabled
  returned 200. Source: `group_vars/all/homeassistant_assist.yml:4` and
  `group_vars/all/access.yml` model capability. Wyoming speech uses the separate
  AI-Lab service, not either LiteLLM URL. Two additional direct local OpenAI
  entries exist; their selection/availability was not established by this audit.
- Active n8n runs on Dashserv, not the retained NUC deployment. Read-only workflow
  inventory found one active LiteLLM HTTP node targeting Local and `home-shopping`.
  This matches `scripts/shopping/deploy_rules_sorter.py:139,179` and the declared
  n8n-shopping capability. Credential-backed execution was not triggered.
- Pi provider settings retain distinct Local and Remote URLs. T3's managed
  container environment contains only the LiteLLM trust-limits option, no direct
  model-gateway override. Provider-specific user authentication/catalogs were not
  exercised; no claim that every T3/pi selected model was verified.

## Risk / unresolved proof

- Grok probes for Sabine, Marian and Nele exceeded the 45-second bound; the same
  route worked for other profiles. This is not evidence of a Local/Remote mistake.
- Managed policy consistency does not cover unmanaged historical clients: both
  gateways still report legacy/unmanaged entries. Their ownership/callers need
  confirmation before changing or deleting grants.
- n8n's encrypted credential-backed node and Pi OAuth/user-provider states were
  inventoried but not invoked with their own credentials. They are **not** marked
  end-to-end verified. No credential exports/decryption were performed.
- Historical benchmark scripts reference old local model aliases. These are
  experiment inputs, not evidence of active scheduled production consumers.
  `scripts/test_asr_stream.py` and `scripts/offline-resilience-test.sh` correctly
  point to Local; streaming ASR was not exercised in this audit.
- `scripts/shopping/benchmark.py` and `benchmark_shopping_mcp.py` still use Local
  for the official shopping/Todoist baseline, while current production ownership
  is Remote. Treat those benchmark paths as stale until their intended test
  identity/selection is verified; do not broaden Local grants to make them pass.
- No exhaustive inventory of arbitrary user scripts, every T3 session/provider,
  or external collectors outside the managed repo was possible from the checked
  configuration. This report must not be read as a blanket all-consumers pass.

## Changes not made

No model choices, fallback choices, key/team permissions, HA entries, n8n workflows,
cron jobs or central services were changed for this audit. The separate Mealie
multipart deployment recreated the local proxy; that is not a route-audit fix.
