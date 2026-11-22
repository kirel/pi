# Mobile uplink incident and recovery — 2026-10-31

## Incident evidence

The user reported exhausted ZTE LTE data volume and carrier throttling. LAN
services remained reachable while external connections were severely impaired:

- Internal DNS, router and NUC were reachable.
- IPv4/IPv6 pings showed approximately 50–60% loss in sampled runs.
- One IPv6 HTTPS transfer received 15,137 of 60,000 requested bytes in 30 seconds
  (about 504 B/s); IPv4 transfers sometimes received no bytes.
- Tailnet pings to Hetzner and Dashserv timed out. Router `gl-mt3000` was reported
  offline by Tailscale; this does not prove that the router itself was offline.
- Pi-hole logged upstream connection and NTP failures; one NTP cycle at 11:52
  succeeded. The outage also blocked online 1Password access and PyPI downloads.
- One NUC netcheck observed Dashserv's public IPv4 address. This proves the exit
  path worked at that instant, not that the tunnel was continuously healthy.

These observations are consistent with the reported throttling, but do not rule
out additional transient network failures. Low traffic on `tailscale0` alone does
not rule out other LAN/WAN bandwidth consumers.

## Temporary intervention and corrected interpretation

A Tailnet-wide IPv4 route MTU/advmss override was deployed on the NUC, in addition
to the earlier Hetzner-specific workaround. Later samples showed zero ping loss,
working Tailnet connectivity and roughly 200/172 kbit/s effective HTTPS rates.
**This was temporal correlation, not proof of a beneficial clamp effect.**
Throttling itself is not evidence of a smaller path MTU.

The proposed `tailscale up --derp-server-region` and `--mtu` arguments were invalid
for the installed CLI. They were never deployed and have been removed from home
and nameserver configuration. There is no DERP pin to deploy. Ordinary
`tailscale up` also does not inherently re-register a node; the earlier report
incorrectly conflated it with forced reauthentication.

The original 8-KiB probe compared end-to-end rate with a bandwidth threshold.
TCP/TLS startup dominated the sample, producing false `degraded` results even
when larger downloads succeeded. It also failed to reject partial/error bodies.
Those classification defects are covered by regression tests now.

## Recovery after volume top-up

Read-only measurements after the user confirmed the cap was lifted:

- IPv4/IPv6: zero loss in the sampled pings.
- Both HTTPS checks: HTTP 200, approximately 0.6 seconds.
- One-million-byte downloads: approximately 400 kB/s (3.2 Mbit/s) on both families.
- Hetzner: direct IPv6 Tailnet pong around 36 ms.
- Dashserv: Frankfurt DERP pongs around 33–45 ms; no direct path established.
- External DNS resolution through the NUC worked.

The recovery configuration disables only the experimental broad clamp, retaining
[the separate Hetzner workaround](hermes-tailnet-mtu-2026-10-27.md). Current settings
are owned by `group_vars/homelab.yml` and `roles/tailscale_router/defaults/main.yml`.

## Quality monitor: degraded is not offline

`scripts/uplink-probe.sh` checks both IP families. The deployed timer and thresholds
are owned by `roles/monitoring/defaults/main.yml`:

- **ok:** both bounded HTTPS samples complete with HTTP 200 and exact expected
  size, with acceptable packet loss, latency and effective transfer rate.
- **degraded:** at least one ping or HTTPS test succeeds, but a family fails, loss
  or latency exceeds its threshold, or a sufficiently large sample is too slow.
  The message explicitly says **reachable but impaired (possible throttling)**.
- **down:** neither family answers ping or completes HTTPS. This describes these
  probes, not proof that every possible internet destination is unreachable.

Kuma has binary up/down status, not a native degraded state. The quality monitor
**Uplink Throughput Probe** reports red for both degraded and down, but its
heartbeat/notification message distinguishes them. Existing reachability monitors
remain separate. An actual carrier cap cannot be distinguished conclusively from
congestion, loss or a faulty test endpoint without carrier/router evidence.

Routine samples are 256 KiB per family every ten minutes: approximately **75 MiB
of response payload per day**, plus protocol overhead. A 512-kbit/s effective-rate
floor detects severe throttling, not whether the link meets its advertised speed.
Manual 8-KiB samples still work but their rate is informational only. Even larger
samples measure startup-inclusive effective rate, not pure line capacity.

## Secret-safe local push

The dedicated `uplink-probe` task obtains the existing named monitor's push token
through Kuma's local authenticated API. If AutoKuma created the monitor without a
push token, the helper generates one locally and sets only that missing field
through the API, preserving existing credentials and monitor settings.
The existing Vault-managed auth token goes
via stdin under `no_log`/`diff: false`. The push URL stays on the NUC: a temporary
0600 file in Kuma's mounted data directory is copied remotely to a root-only curl
configuration and the staging file is removed in `always`. No token is printed,
returned to the controller, embedded in systemd units or passed in curl argv.
The heartbeat uses loopback, independent of WAN/DNS/Caddy. Kuma must already have
created the AutoKuma-owned push monitor before the dedicated task can run.

Push rejection/transport failure returns exit 3 (systemd failure). Probe outcomes
0/1/2 are successful service executions, with quality conveyed in the heartbeat.

## Scoped deployment and verification

```sh
.venv/bin/ansible-playbook setup.yml --tags tailscale-mtu,uplink-probe --limit homelab
```

This does not run `tailscale up`, restart Tailscale, or touch unrelated monitoring
containers with `pull: always`. For a new installation, deploy the owning monitoring
role first so Kuma and the AutoKuma monitor exist.

On the NUC verify:

```sh
systemctl is-active tailscale-tailnet-mtu.service  # inactive after rollback
systemctl is-enabled tailscale-tailnet-mtu.service # disabled
ip -4 rule show                                  # no rule 5110
ip -4 route show table 1053                      # absent/empty
ip -4 route show table 1052                      # Hetzner /32 retained
systemctl start uplink-probe.service
journalctl -u uplink-probe.service -n 10
systemctl list-timers uplink-probe.timer
```

Check a fresh persisted Kuma heartbeat and its message, not only green container
health. Never print the push configuration or monitor token. The broad clamp can
be re-enabled through its owning boolean and `tailscale-mtu` tag only if independent
path-MTU evidence justifies it. Do not automatically restore it for throttling.

## Verified deployment (2026-10-31, after top-up)

Scoped deployment completed on `homelab-nuc` without restarting Tailscale or pulling
images. The broad service is inactive/disabled and rule 5110 is absent; the Hetzner
service remains active with its /32 route in table 1052. After removal, Hetzner
answered directly over IPv6 and Dashserv through Frankfurt DERP. Both public HTTPS
checks returned 200. Latency varied; this is not a controlled throughput benchmark.

At 13:39:37 UTC the deployed 256-KiB probe recorded zero loss on both families,
complete HTTPS transfers in 0.845/0.915 seconds and effective rates of approximately
2.48/2.29 Mbit/s. Kuma monitor 69 persisted a fresh **UP** heartbeat with that message;
the service reported `Result=success`, `ExecMainStatus=0`. The push config is root-only
0600 and the staged credential file was removed. Synthetic regression tests cover
slow-but-complete transfer (**degraded**, possible throttling), complete outage
(**down**), partial/error responses, one-family failures and rejected heartbeats.
No artificial outage was injected into production or sent to notifications.

## Deferred work

No router SQM, new WireGuard tunnel, LLM routing change, or bulk backup/update
restart was performed as part of this scoped recovery. Larger offline-resilience
tests can be run separately; some deliberately disrupt connectivity.
