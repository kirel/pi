# Direct Hermes dashboards

Run `uv run ansible-playbook hermes-dashboard-ingress.yml`. This scoped playbook
changes only Caddy dashboard publishing; it does not restart Hermes or alter its
configuration, credentials, OAuth state, or session store.

Hetzner uses the existing host Caddy and a dedicated drop-in bound to its Tailnet
address. The dashboard itself listens with HTTP on loopback; the older remote
port 9119 used Tailscale TLS. Preserve the Host and Origin overrides from the
service catalog.

AI Lab uses `hermes-dashboard-ingress`, bound only to its LAN address. Its Caddy
image must already exist locally: the initial rollout transferred the unchanged
`hermes-agent-caddy:2.11.4` image from Hetzner with Docker save/load. The playbook
never pulls or builds. Regfish credentials are confined to the private Caddy
environment file; state is in dedicated Docker volumes. DNS is managed separately.

Validate TLS and anonymous login redirects, then use an existing authorized
login to verify dashboard access. A redirect alone does not prove authenticated
access. Do not mint synthetic sessions from signing secrets.

Rollback: restore the previous DNS routing first. Remove the new Hetzner drop-in
and reload host Caddy; stop the local ingress container if returning to NUC
publishing. Do not delete Caddy volumes or application state. Initial Hetzner
Caddy backup: `/var/backups/20261101-hermes-dashboard-ingress/` (root-only).
