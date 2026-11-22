# CPA update and Carbon availability, 2026-11-10

Active path verified from Daniel's live bare-metal Hermes `OPENAI_BASE_URL`:
`https://litellm-remote.kirelabs.org/v1` → Dashserv Remote-LiteLLM →
`http://cpa:8317/v1` (30 configured routes) → `litellm-remote-cpa-1`.
Local-LiteLLM's live config contains only local inference routes. The NUC's old
`cli-proxy-api` v8.0.7 was left untouched.

## Update

- Latest stable upstream: https://github.com/router-for-me/CLIProxyAPI/releases/tag/v8.0.64
- Old binary: v8.0.57, commit c2f402b.
- New binary: v8.0.64, commit 905637d, built 2026-11-10T11:37:45Z.
- Image pulled fully before replacement; digest
  `sha256:362e7ac699a0f2608d7c55f8f8cb764e5afbfe4ed22aadc26fcb147eecbf2a03`.
- Existing `roles/litellm_remote/files/update-image-models.py` executed with
  the owning image pin and an empty models list: only CPA recreated, zero added
  routes, no LiteLLM restart. Subsequent check returned `changed: false`.
- CPA authenticated models HTTP 200; Remote-LiteLLM readiness passed in the
  existing updater. New CPA running with zero restarts.
- All nine neighboring container IDs, image IDs and start times unchanged.
- CPA config and LiteLLM config SHA-256 unchanged; auth filenames unchanged.
  OAuth files were not read, copied, or edited. Existing mounts preserved.
  Usage Keeper and its database were not modified by this operation.
- Rollback image retained locally:
  `litellm-remote/cpa-rollback:20261110-v8.0.57` (original image ID
  `sha256:145188aacc0646b6e2a34cded1052b5b41575545d8b0341f3cc70449e51b5cf6`).
- Native updater backup on Dashserv:
  `/opt/litellm-remote/image-models-backup-2xwbbbei`.
- Before-state evidence on Dashserv:
  `/opt/litellm-remote/cpa-update-before-20261110.json` (root-only).
  Roll back only CPA through the same scoped updater using the retained image
  and `models: []`; never restore the whole stack for this update.

## Real authenticated baseline

Direct CPA `/v1/chat/completions`, existing API key consumed in-process;
management key resolved only in-process from the explicitly authorized
1Password Hermes item. No credentials appear in this report.

- Requested model: `gemini-3.8-flash-high`.
- Input: `Reply exactly CPA_BASELINE_OK`; max_tokens 128, stream false.
- HTTP 200; returned model: `gemini-3.8-flash-n`.
- Completion: `CPA_BASELINE_OK`; finish_reason `stop`.
- Route evidence: direct request to running CPA bridge address, not LiteLLM;
  account-specific management catalog assigns the requested model to
  Antigravity, with one enabled active Antigravity account
  (`auth_index: 4d4e5b6c86217448`). Returned model differs from requested model
  as recorded above; completion text is not identity evidence.

## Carbon result: unavailable, inference blocked

Before and after the update, CPA `/v1/models` and the enabled Antigravity
account's `/v0/management/auth-files/models` returned HTTP 200 but no Carbon.
`gemini-4-argon-high` is present and was not treated as Carbon or substituted.

After the update, authenticated Google `v1internal:fetchAvailableModels`
requests through CPA management `api-call` (account selected by auth_index,
server-side `$TOKEN$`, no OAuth file access) returned HTTP 200 from all of:

- `daily-cloudcode-pa.googleapis.com`
- `cloudcode-pa.googleapis.com`
- `daily-cloudcode-pa.sandbox.googleapis.com`

The requests used the upstream CPA source's Antigravity client version floor
2.29.0. None of the complete response trees contained a Carbon ID or display
name. The v8.0.64 embedded model registry also contained no Carbon entry.
Consequently there is no provider-returned exact Carbon model ID to request:
no guessed model ID, alias, substitute, fallback, or fabricated inference result
was used. Carbon requested/returned IDs, inference HTTP and completion are
unavailable because the exact ID is absent. Account entitlement versus rollout
versus proxy support cannot be conclusively separated from these results.

Google's announcement says Carbon starts rolling out to AI Ultra subscribers:
https://antigravity.google/blog/gemini-4-carbon-in-google-antigravity
This is not evidence of this account's entitlement. No account, subscription,
authentication, or allowlist settings were changed.
