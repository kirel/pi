# Obsolete Home Assistant LLM connection removed

Removed the `local_openai` entry for `http://192.168.50.5:4000/v1` using
Home Assistant's supported config-entry REST API. Removed its nonpreferred
Assist pipeline through the native WebSocket API before deleting the entry.
No direct `.storage` edits and no HA restart.

The removal also cleaned up the entry's three obsolete entities:

- `conversation.home_nano_ai_agent`
- `ai_task.home_smart_ai_task`
- `ai_task.local_llm_server_home_vision_ai_task`

No active automation, script or dashboard consumers were found. Native registry
cleanup removed their entity/device links. Historical backups and cached restore
state are not active configuration and were left alone.

Verified via API and persisted state: the obsolete entry/pipeline/entities are
gone; all other config-entry settings and pipelines are unchanged; the preferred
Hermes Local pipeline remains preferred. Both local and remote Hermes conversation
entities still exist. Home Assistant remains RUNNING with the same container ID,
image, start time and restart count. Public LiteLLM model aliases were not removed.

A private targeted backup, including the entry's credential-bearing configuration,
remains only on the HA host at
`/root/ha-backups/remove-obsolete-llm-20261109T052737Z` (mode 0700).
No credential values were exported into these artifacts.

Evidence: `api-result.json`, `state-checks.json`, `verification.json`.
This cleanup resolves the legacy-entry caveat in the earlier HyperQwen migration
report; it does not change the active HyperQwen serving configuration.
