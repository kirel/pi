# CPA OpenAI quota monitoring

Uptime Kuma's `CPA OpenAI Restquote (%)` HTTP JSON Query monitor calls CPA
directly every 300 seconds. No polling script or Usage Keeper session is needed.
AutoKuma owns the monitor through its static file provider.

Configuration lives in `roles/monitoring/defaults/main.yml`:

- `monitoring_cpa_codex_auth_index`: CPA's stable credential index. Update it
  when replacing the OpenAI account; new accounts are not discovered automatically.
- `monitoring_cpa_quota_min_remaining`: minimum healthy percentage, initially 20.
- `monitoring_cpa_quota_notifications`: existing Kuma notification IDs 1
  (Home Assistant Alarm) and 3 (Mein Telegram Alarm).

CPA's management `api-call` endpoint fetches `wham/usage` with server-side OAuth
token substitution. The JSONata expression returns the lowest remaining
percentage across the returned primary and secondary windows. Window duration
comes from OpenAI; a primary window is not necessarily a five-hour window.
Missing secondary windows are supported. Invalid/missing quota data, expired
reset times, upstream failures and explicitly blocked accounts fail the check.

Healthy means remaining quota is at least 20 percent. A failed check is retried
after 60 seconds before notification. Recovery uses the same threshold; there
is no separate hysteresis threshold. API errors also trigger the monitor.

The CPA management key comes from Ansible Vault. The rendered AutoKuma JSON
files have mode `0600`; rendering suppresses output and diffs. Kuma stores the
request authorization in its own database. Do not print monitor headers or
export complete monitor definitions into logs or chat.

Deploy only the static monitor configuration, without restarting services:

```sh
uv run ansible-playbook setup.yml --syntax-check
uv run ansible-playbook setup.yml --tags monitoring-config --limit homelab
```

Allow one AutoKuma sync interval (30 seconds), then check Kuma for an active
JSON Query monitor, the measured remaining percentage and both notification
assignments. A live healthy check does not itself test notification delivery.

The expression was checked against the running Kuma engine with single and
dual windows, the exact threshold, low remaining quota, missing windows,
missing percentages, an invalid second window, expired reset times, blocked
accounts and an upstream error.
