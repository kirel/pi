# Native T3 Code on Dashserv

`t3-dashserv.yml` installs the native runtime as a dedicated unprivileged account,
updates the existing Dashserv resolver and reloads its Caddy ingress. The service
URL, listener and DNS record belong to `services.t3-code-dashserv` in
`group_vars/all/services.yml`. Versions and account paths belong to role defaults.
The existing AI Lab Docker instance is independent.

```sh
uv run ansible-playbook t3-dashserv.yml
```

The account has no sudo or Docker-group membership. Provider login and T3 Connect
linking are per-instance operations; do not copy another instance's identity or
live database. Use `sudo -u t3 -H /home/t3/.local/bin/t3` for management.
The system service is `t3-code.service`. Chrome's AppArmor exception permits user
namespaces for this account's downloaded browser, without disabling its sandbox.

The root cron job creates seven daily local recovery archives in
`/var/backups/t3-code`, including workspaces, credentials and online SQLite
snapshots. Runtime downloads and browser caches are excluded. Archives are
private and contain secrets; never print their contents. This is local recovery,
not offsite protection. Restore into a separate directory with T3 stopped and
preserve a backup of the current target before replacing it.

Verify HTTPS using the normal domain, a provider-backed thread, a sandboxed
browser launch, and a Codex sandbox write-denial test. An HTTP 200 alone does not
prove authentication or agent execution. Connect linking needs the user's login.
