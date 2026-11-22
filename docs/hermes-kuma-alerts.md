# Uptime Kuma alerts in Hermes Projects

Kuma sends monitoring events over Tailscale to the small forwarding service
at `100.82.91.51:8645/webhooks/uptime-kuma`, which continues one Hermes session.
The existing Hermes gateway delivers the result to
Telegram group `-1003552388158`, Homelab topic `10983`.

The route performs brief read-only diagnosis for outages, confirms recoveries,
and only acknowledges test events. It does not authorize automatic repairs.
The existing Hermes subscriptions and personal `config.yaml` are preserved.

## Source of truth

- `group_vars/all/monitoring_hermes.yml`: endpoint, Telegram destination and prompt.
- `group_vars/all/monitoring_hermes_secrets.yml`: dedicated encrypted route secret.
- `roles/monitoring/defaults/main.yml`: AutoKuma notification `hermes-projects`.
- `roles/monitoring/templates/autokuma.toml.j2`: default notification for generated monitors.
- `monitoring-hermes-webhook.yml`: targeted, idempotent subscription and notification deployment.

The forwarding service accepts the shared secret through `X-Gitlab-Token`. The connection uses
the encrypted Tailnet path; no public endpoint is needed. Secrets are rendered only into protected runtime files with Ansible
output/diffs suppressed. The dynamic subscription is hot-reloaded without a
Hermes restart.

The webhook sends selected event fields, never the full monitor object, which
can contain authorization headers and other credentials. AutoKuma's Tera raw
block preserves the Liquid expressions that Kuma evaluates when sending.

## Deployment

```sh
uv run ansible-playbook monitoring-hermes-webhook.yml --syntax-check
uv run ansible-playbook monitoring-hermes-webhook.yml
```

Only AutoKuma restarts if its defaults change. Allow up to two 30-second sync
cycles for notification creation and monitor association. Existing unrelated
notification assignments must remain intact.

AutoKuma replaces the notification selection when defaults are supplied, so
the defaults explicitly retain Kuma IDs 1 and 3. Existing exceptions are
preserved: Borgmatic uses only ID 3.
Hermes is added to all of these through `notification_name_list`. Future
AutoKuma monitors inherit Hermes; the notification is also a UI default for
manually created monitors.

Verify the Hermes notification is assigned to every monitor, unauthenticated
requests return HTTP 401, and a marked test event sent with Kuma's webhook
provider reaches Projects topic 3. Do not dump notification definitions or
monitor headers while checking.

## Shared monitoring conversation (2026-10-28)

Kuma now targets the small `kuma-runs.service` on Hetzner port 8645. It uses
Hermes' existing Runs API with `X-Hermes-Session-Key: homelab-monitoring`, then
sends the result through the existing gateway's delivery-only
`uptime-kuma-result` webhook (Projects topic 3, with transcript mirroring).
The original `uptime-kuma` subscription is retained for rollback.

There is no second incident database or correlation engine. Hermes retains
history and correlates alarms itself. Source `home` / `dashserv` disambiguates
monitor IDs. The small adapter serializes calls and uses the Runs idempotency
key. In-flight tasks are memory-only; process interruption may lose pending
work. Failures are visible in `journalctl --user -u kuma-runs`. Independent
critical Kuma Telegram notifications remain enabled. This is not exactly-once
delivery, and mirroring reports into Telegram does not merge Telegram replies
back into the monitoring conversation.

The `homelab-monitoring` skill is installed only for bare-metal Daniel. Beszel
uses a verified `readonly` user assigned to existing systems. Dozzle is exposed
through its native `/api/mcp` on Tailnet address `100.124.155.112:18019`.
Caddy accepts only the local/Dashserv LiteLLM hosts with a dedicated bearer
credential. The central `litellm_mcp_servers.dozzle` definition grants the
`home_admin` capability group. All five Dozzle tools are read-only. No Beszel
helper, Docker exec or configuration writes are exposed.
Private credentials are stored in a 0600 file on the Hermes host; the new
credentials are encrypted in Ansible Vault. Do not print credential files.

Deploy access and the worker before switching notifications:

```sh
uv run ansible-playbook hermes-monitoring-access.yml
uv run ansible-playbook setup.yml --tags caddy --limit homelab
uv run ansible-playbook monitoring-hermes-webhook.yml
```

The diagnostic skill documents Beszel 0.18.7 REST and Dozzle v10.10.0 native MCP;
recheck those examples on version upgrades. New Beszel hosts need a rerun of
the access playbook. For rollback set the Kuma URL back to port 8644 and the
original `uptime-kuma` route, redeploy local/cloud notification definitions,
then stop the forwarding service. Existing Hermes manual config and Craft MCP
are untouched.

The relay resolves API_SERVER_KEY through bare-metal Hermes' existing 1Password
reference; when the op CLI has no login, it consumes only that field from Hermes'
existing private op cache. It does not write a second API credential copy. After
rotating this credential restart the relay. A missing/invalid cache fails closed.

Live verification on 2026-10-28:
- Two real Runs API turns shared one session and recalled a test word.
- Authenticated relay test reached the delivery webhook; missing auth returned 401.
- Both live Kuma notification configurations point to port 8645 with source labels.
- Bare-metal Hermes itself read five Beszel systems and fresh statistics, 96
  Dozzle containers, and a bounded 32768-byte log response (HTTP 200).
- Beszel system writes were denied (404); Dozzle missing credentials and exec
  routes were denied (403).
- Five relay tests and scoped Ansible lint passed; repeat deployment changed 0.
- Caddy briefly restarted unsuccessfully during a port collision; moved the
  machine endpoint to free port 18019. Caddy running and LiteLLM readiness 200
  verified after recovery. No durability/outage test of in-flight relay tasks.

## Native Dozzle MCP (2026-10-28)

The hub keeps its existing v10.10.0 image pinned by digest. Enable native MCP,
then deploy Caddy and both LiteLLM catalogs:

```sh
uv run ansible-playbook setup.yml --tags dozzle,caddy --limit homelab
uv run ansible-playbook setup.yml --tags llm-tools-config --limit homelab
uv run ansible-playbook monitoring-mcp.yml
uv run ansible-playbook monitoring-hermes-webhook.yml --limit ubuntu-8gb-fsn1-1
```

`monitoring-mcp.yml` reconciles only the Dozzle entry from the central catalog
into Dashserv's independent snapshot; it does not restore or synchronize its
other configuration/database. Recreates the proxy only when that entry changes.
Hermes uses its existing LiteLLM MCP connection and key; manual configuration
and Craft stay untouched. Dozzle credentials no longer reside in Hermes' skill
credential file. The former machine REST routes are closed. Session routing
remains `homelab-monitoring` pending a separate decision.

Native Dozzle logs have a time window but no line/byte limit in this version;
prefer keyword search and a one-minute window on busy containers.

MCP validation: all five tools succeeded through Dashserv with the real Hermes
key. Local and remote restricted `home_admin` keys discovered Dozzle; the local
key also called `list_hosts`. Explicit unrelated `web` keys saw no Dozzle tools
and were denied a direct call. Temporary validation keys were deleted.
Scoped lint and repeat remote deployment passed (changed=0). The local proxy
briefly failed while an Ansible Vault scalar was emitted as a YAML tag; applying
`trim` before serialization fixed it. Readiness returned 200. Local calls require
the authenticated Docker bridge source `192.168.32.0/24` in addition to Tailnet.

After restarting the bare-metal gateway to refresh its cached catalog, a real
Hermes run (`run_fb9f1d9f8b8747ccbf484e39b2822280`) discovered and called
`mcp__litellm__dozzle_list_hosts`, returning four hosts. Both LiteLLM readiness
checks returned 200. Dozzle repeat deployment changed=0. Missing authentication,
the former REST route and an exec route all returned 403. The earlier discovery
test using the stale catalog was stopped; session routing was not changed.

## Homelab topic session (2026-10-28)

New alarms use the actual Homelab topic conversation, not the earlier separate
`homelab-monitoring` key. Before each alarm, the relay reads the canonical
`state.db.gateway_routing` row for scope `/home/daniel/.hermes/sessions` and key
`agent:main:telegram:group:-1003552388158:10983`, read-only. Missing or suspended
routing fails closed rather than creating an unrelated session. Resets are picked
up on the next event; compression continuation is resolved by the Runs API.
No caller-supplied conversation_history is sent.

The existing result webhook delivers to topic 10983 with mirror_to_session=false:
the run already wrote its answer to the topic session. The LLM sends no Telegram
messages itself. Existing history in the old monitoring session is not copied.
Hermes' native durable turn lease serializes concurrent writers and reloads the
latest transcript after contention. The relay continues serializing its alarms.
Its existing memory-only queue and failure logging limits still apply.

Deploy: `uv run ansible-playbook monitoring-hermes-webhook.yml --limit ubuntu-8gb-fsn1-1`.

Never call `/v1/runs` synchronously from a Hermes turn while targeting that
turn's own session: the caller holds the lease that the nested run needs. The
external Kuma adapter avoids this self-deadlock. During validation an existing
Telegram turn was polling exactly such a nested call; a gateway restart cleared
it before repeating the external concurrency test.

Validation: six adapter tests passed, including missing routing and a changed
session ID after reset. Two simultaneous external Runs API calls completed in
`20260825_104943_c4ec14fd` (`run_1b6acb8739f843dea3983b1464182e2c` and
`run_371914eb13d1491093c94806a10a0188`). The subsequent real relay test
`run_f3b079123f934553af2191e07d75dc7a` finished including successful delivery-webhook
response. All three test inputs and three answers exist in the topic transcript,
without duplicate mirroring. No live topic reset was performed; reset resolution
was tested against an isolated SQLite fixture. Scoped lint passed, and repeat
configuration deployment changed=0 (the later skill warning was one extra copy).
