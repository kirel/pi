# Remote subscription models, 2026-11-11

Follow-up: the existing NUC Claude login has since been transferred to Remote-CPA.
See `../../cpa/2026-11-11-consolidation/REPORT.md`; the missing remote login
below describes the earlier test state, not the current authentication state.

Status: Gemini configuration deployed; Argon verified, Carbon upstream blocked.
Claude Pro remains blocked on Daniel's native login and subsequent strict ACL isolation.
This is not a completed Claude rollout.

## Exact results

- `gemini-4-argon-high`: direct CPA HTTP 200, backend response model
  `gemini-4-argon-trial`, output exactly `OK`. Account route class: existing
  Antigravity OAuth subscription. Through Remote LiteLLM the response model is
  `gemini-4-argon-high`; this is not evidence that the upstream returned that ID.
- `gemini-4-carbon-high`: actual authenticated direct CPA inference HTTP 400,
  `invalid_request_error`, code `model_not_found`, message
  `unknown provider for model gemini-4-carbon-high`. Same HTTP 400 through all
  eight tested allowed consumer identities. No substitute or fallback used.
- The current official CPA catalog now contains Carbon. The running v8.0.64
  supports native `models.catalog`; its hot reload uses the pinned official
  `effbac168acf1bc14ebdbd1c97de8264ac449f0f` catalog. Native model refresh HTTP 200.
  Nevertheless the account-specific CPA catalog still omits Carbon. A fresh
  server-token-substituted Google `fetchAvailableModels` call returned HTTP 200
  without Carbon. CPA filters its native catalog against account capability hints.
  Catalog support is present; this account's routability remains unqualified.
- Claude public IDs remain exactly `claude-fable-5-2`, `claude-sonnet-5-5`,
  `claude-haiku-5-5`, `claude-opus-5-5`. All four exist in CPA's upstream static
  Claude registry, but Remote CPA has **zero Claude OAuth credentials**.
  Existing credentials are Antigravity, Codex, xAI and Meta. No Pro inference
  was attempted using a different provider/account. No Pro routes or grants deployed.

## Grants and real tests

Added both exact Gemini IDs to existing keys `hermes`, `hermes-ailab-local`,
`hermes-multipurpose`, `hermes-anna`, `hermes-marian`, `hermes-nele`,
`hermes-sabine`, `pi-remote`, `daniel-coding-agents` and their five existing
Hermes teams. No wildcard added. Existing wildcard rights retained, not expanded.
Coding identity evidence: existing Pi Remote provisioning and the recorded real
Codex consumer in `docs/litellm-segregation-2026-10-31.md` (coding alias), plus
live key readbacks. No client was classified solely by a guessed name.

- Actual scoped credentials: all five family Docker Hermes, Local Docker
  Hermes, declared managed bare-metal Hermes key, and Pi Remote key from its
  existing 1Password reference. All eight see both names and return Argon
  HTTP 200, exact output `OK`; all eight return Carbon HTTP 400.
- Bare-metal check used its existing managed encrypted key, not a new key;
  gateway process environment did not contain the model credential. This does
  not prove a new interactive Hermes session or model picker refresh.
- All four Claude inference names return HTTP 403 for each of the five family
  keys: 20 negative inference checks. Mealie returns HTTP 403 for all six names.
- `daniel-coding-agents`: exact model grants read back; actual inference credential
  not extracted. Coding class's actual inference proven with Pi's scoped key.
- Full sanitized inventory: 14 keys, 10 teams, four users in `remote-after.json`.
  Global wildcard route and broad legacy teams/users still exist. Only global
  named alias is `home-remote` to the existing Google route; fallbacks are empty.
  These broad paths MUST be isolated before any Claude Pro route is enabled.
  Family denial today does not qualify future Claude wildcard isolation.
- `/model/info` readback contains both exact `openai/gemini-4-*-high` routes
  at `http://cpa:8317/v1`, and no four requested Pro routes. Key/team
  readbacks contain both exact Gemini IDs. Old `-cpa` Argon and Antigravity
  Claude routes, all previous grants and defaults remain intact.

## Changes and deployment

Only this task's edits:

- `group_vars/all/llms.yml`: two exact Gemini routes (Remote CPA address).
- `group_vars/all/access.yml`: both IDs in existing broad Hermes model profiles.
- `group_vars/dashserv.yml`: pinned native CPA catalog source.
- `litellm-remote-subscription-models.yml`: targeted routes and explicit grants.
- Existing `roles/litellm_remote/files/update-image-models.py`: reuse current
  image, optional source route template and native catalog hot reload; optional
  catalog membership prerequisite for user-requested unpublished IDs.
- Existing `roles/litellm_remote/files/update-image-grants.py`: support selected
  bare-metal/no-team clients and explicit additions alongside existing wildcards.
- This evidence directory, including inert `claude-pro.pending.yml` preparation.

`uv run ansible-playbook litellm-remote-subscription-models.yml --syntax-check`
and Python compile checks passed; `git diff --check` passed.
Targeted apply succeeded; repeat apply: `changed=0` (`idempotence.txt`).
Only proxy recreated, image unchanged. All nine neighbors' IDs, images and
start times unchanged, including CPA, PostgreSQL, Redis and Caddy. No Hermes
restart, no image upgrade, no DB/OAuth reset. Unrelated dirty work preserved.
The initial catalog-membership-gated attempt rolled back cleanly before the
successful exact-ID deployment; the final route permits Carbon requests so its
real backend error remains observable.

## Reproduce checks

Run from repository root; only sanitized outputs are printed:

```bash
uv run ansible-playbook litellm-remote-subscription-models.yml --check
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no daniel@77.90.42.61 'sudo python3 -' < experiments/subscription-models/2026-11-11/accept-cpa.py
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no daniel@77.90.42.61 'sudo python3 -' < experiments/subscription-models/2026-11-11/inspect-remote.py
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no daniel@100.82.91.51 'python3 - family' < experiments/subscription-models/2026-11-11/accept-consumer.py
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no daniel@192.168.50.10 'sudo python3 - local' < experiments/subscription-models/2026-11-11/accept-consumer.py
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no daniel@192.168.50.10 'python3 - pi' < experiments/subscription-models/2026-11-11/accept-consumer.py
uv run python experiments/subscription-models/2026-11-11/accept-managed.py
```

The consumer check asserts Argon success and family Claude denial. Carbon's
HTTP 400 is captured, not treated as a successful acceptance result.

## Rollback

Private root-only route/config snapshot on Dashserv:
`/opt/litellm-remote/image-models-backup-o6q9f15c`.
Private key/team before-images:
`/opt/litellm-remote/image-grants-before-b2to2z2f.json`.
No credentials are copied into this report.

Restore only model lists using the before-image's `identity`, `path` and
`models` via native `/key/update` and `/team/update`; preserve other fields.
Remove only the two new model entries from the live config (or restore the
snapshot if no later edits), restore the prior CPA catalog setting in place
(preserve its bind-mounted inode), and use the existing remote proxy reload
with its current image. Never restore the DB, OAuth state or entire stack.
Revert only this task's source additions; these files contained unrelated edits.

## Required Claude user action

Daniel must run this interactively and authenticate the **new Pro subscription**:

```bash
ssh -t daniel@77.90.42.61 'sudo docker exec -it litellm-remote-cpa-1 ./CLIProxyAPI -config /CLIProxyAPI/config.yaml -claude-login -no-browser'
```

Paste any callback URL only into that terminal, never chat. Do not select paid
Console/API credits or enable extra usage. After login, verify subscription
identity and exact model entitlement, set a native per-credential `claude-pro`
prefix, isolate every wildcard/unrelated access path, then enable and test only
Local, bare-metal and actual coding clients. The pending manifest is not imported
by any playbook and is deliberately unexposed until those conditions hold.

Official references:
- https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan
- https://support.claude.com/en/articles/9876003-why-is-claude-api-usage-billed-separately-from-my-paid-claude-plan
- https://github.com/router-for-me/CLIProxyAPI/blob/v8.0.64/config.example.yaml
- https://github.com/router-for-me/CLIProxyAPI/commit/effbac168acf1bc14ebdbd1c97de8264ac449f0f
