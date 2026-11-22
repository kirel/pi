# Homelab

Ansible configuration for a homelab spanning home servers and cloud hosts.
The repository started with a Raspberry Pi; it now manages networking,
container services, home automation, media, backups and AI infrastructure.

## Overview

- **Home:** DNS/DHCP, Caddy reverse proxy, Pocket ID authentication, application
  services and the central LiteLLM/MCP gateway.
- **AI Lab:** GPU inference and speech services, media generation, gaming,
  local Hermes and T3 Code.
- **Hetzner:** bare-metal Hermes and Docker Hermes agents.
- **Dashserv:** remote LiteLLM snapshot, independent monitoring and networking.
- **Backup NAS:** offsite storage and backup infrastructure.

Host addresses and SSH users belong in [inventory](inventory); role placement
and deployment tags belong in [setup.yml](setup.yml). Proxied services and
URLs are defined in the [service catalog](group_vars/all/services.yml).

## Home uplink and DNS

The LAN gateway is the **GL.iNet Beryl**, upstream of which is the Vodafone
cable Homebox (DS-Lite), since 2026-11-02. LTE is disconnected.

- **IPv4 and IPv6:** use Vodafone directly. Beryl has no selected Tailscale exit
  node. The old native IPv6 exit-bypass rule and NUC MTU clamps are disabled by
  their owning roles; deploy using `router-ipv6.yml` and the `tailscale-mtu` tag.
- **Tailnet:** preserve GL.iNet NAT, subnet routing, split DNS and scoped
  Tailnet-to-LAN SNAT for remote access. The separate Hetzner Docker userspace
  sidecar MTU setting also addresses Dashserv-to-Hetzner traffic and remains
  independent of the retired home LTE tunnel.
- **DNS:** prefer NUC Pi-hole; nameserver-pi is a backup, not the first resolver.
  Keep the offline Pi out of active DHCP/split-DNS membership in
  [internal_dns.yml](group_vars/all/internal_dns.yml). Static host and container
  resolver lists have separate owners (AI Lab: [host variables](host_vars/ailab-ubuntu.yml);
  services: their Compose tasks). DNS clients do not universally enforce strict
  primary/backup ordering; verify the active resolver as well as configuration.

Test IPv4 and IPv6 separately from a LAN host **and the affected container**.
For T3 Connect, distinguish outbound TCP 7844 failures from relay registration
errors; see the [agent diagnostics](AGENTS.md#network-and-t3-diagnostics).
Tunnel status alone is not an end-to-end LAN IPv4 health check.

## Getting started

Use [uv](https://docs.astral.sh/uv/) to install the project dependencies:

```bash
uv sync
uv run ansible-galaxy install --force-with-deps -r requirements.yml
```

[ansible.cfg](ansible.cfg) selects the inventory and controller-local Vault
password file. Access to the hosts and the Vault password must already be
available; Git alone does not restore host-local application state or secrets.

```bash
# Deploy the main playbook
uv run ansible-playbook setup.yml

# Example: deploy only Home Assistant
uv run ansible-playbook setup.yml --tags ha --limit homelab
```

Use the scoped playbooks and tags for individual changes. The main playbook
does not include every standalone reconciliation or migration playbook.
[AGENTS.md](AGENTS.md) maps changes to their owning files and deployment paths.

## Configuration and operations

- **Models, aliases and inference commands:** [LLM configuration](group_vars/all/llms.yml).
  Runtime images and backend defaults: [inference defaults](roles/llm_inference/defaults/main.yml).
  Model choices, context sizes and versions are maintained there, not duplicated here.
- **LiteLLM and MCP:** [role guide](roles/llm_tools/README.md),
  [remote gateway](docs/litellm-remote-2026-10-21.md),
  [T3 MCP and remote SSO](docs/t3-mcp-litellm.md).
- **Hermes:** [bare-metal runtime](roles/hermes_baremetal/README.md) and
  [Docker agents](roles/hermes_docker/README.md).
- **Authentication:** [Pocket ID](docs/pocket-id.md) and
  [LiteLLM SSO](docs/litellm-pocket-id.md).
- **DNS and network:** [internal resolver configuration](group_vars/all/internal_dns.yml),
  [public DNS management](roles/regfish_dns/README.md),
  [DNS failover](docs/dns-failover-2026-10-22.md).
- **Monitoring and Homepage:** [AutoKuma and Cloud Kuma](docs/autokuma.md),
  [Hermes alerts](docs/hermes-kuma-alerts.md).
- **T3 Code:** [deployment and persistence](roles/t3_code/README.md).
- **Storage and backups:** [ZFS](roles/zfs/README.md),
  [offsite backup](docs/backup-offsite.md), [backup NAS](docs/backupnas.md).
- **Media and speech:** [generated-media archival](docs/ai-generated-media-archival.md),
  [TTS voice maintenance](docs/tts-voices.md), [streaming ASR](docs/home-asr-streaming.md).

[docs/](docs/) contains operational guides and dated investigation reports;
[experiments/](experiments/) contains benchmark procedures and results.
Dated measurements and migration reports describe their recorded state, not
necessarily the current configuration. Read the owning variables and tasks
before applying their commands to today's deployment.
