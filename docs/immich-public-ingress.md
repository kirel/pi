# Public share links on Dashserv

The private Immich hostname, upstream and Pi-hole CNAME stay in the service
catalog. Public DNS for that same name points to Dashserv. Keep the NUC site
internal. The public Docker mapping terminates on a separate Caddy listener
with strict SNI and no routes to the private sites.

`services.<name>.public_ingress` opts a service into the public listener.
Each rule matches one method and the complete original URI. The path and
optional query are anchored regular expressions. Query order matters. Only
the configured cookie is reconstructed after removing request headers.
`authorize` makes a GET to the same upstream with the original query and
requires a 2xx response before proxying. The backend still checks whether
the requested asset or album belongs to that share. Preserve both checks.

## First publication

Run from the repository with `uv run ansible-playbook`.

1. Check `immich-ingress.yml --tags private --check` and apply the same scope.
   Both Pi-holes must already have the local mapping. Only the Immich site
   may change on the NUC.
2. Check `dashserv-ingress.yml --check`. Run with `-e ingress_phase=stage` and
   retain the reported backup directory. Check DNS-01 issuance, inspect
   the active Caddy routes independently and test the Docker-only listener
   with the real hostname and certificate. Keep the backup for any restaging.
3. Run `dashserv-ingress.yml -e ingress_phase=publish -e ingress_backup=DIR`.
   Only Caddy is recreated, using its current image. Check all private
   services. From outside the Tailnet, resolve the name to the public IP for
   this test only. Use temporary synthetic assets and no URL or header logs.
4. Verify individual and album rendering, correct and incorrect passwords,
   locked and unrelated media, expired or invalid shares, writes, original
   files, private hosts, login and administration. Close the listener on failure.
5. Check `immich-ingress.yml --tags public-dns -e dns_direction=publish --check`
   and apply that scope. A type migration requires two Regfish operations.
   Check mode plans the removal first because the CNAME conflicts with the A
   record. Verify authoritative and recursive answers, both internal resolvers,
   and repeat the external HTTPS checks. Delete and verify all fixtures.
6. Repeat the checks after Immich upgrades. The rules target the native photo
   viewer. Video playback, uploads and original downloads are outside this policy.

## Rollback

Before restoring, compare the backup with the current private sites, Compose
and firewall to avoid reverting intervening changes. From the same revision run

```sh
uv run ansible-playbook dashserv-ingress.yml -e ingress_phase=rollback -e ingress_backup=DIR
uv run ansible-playbook immich-ingress.yml --tags public-dns -e dns_direction=rollback --check
uv run ansible-playbook immich-ingress.yml --tags public-dns -e dns_direction=rollback
```

The first command removes the firewall exception and restores the private
publication. The DNS commands restore the previous home CNAME. Verify the
public socket is closed, all private routes work, and DNS converges. Keep the
NUC private. Revert the corresponding catalog and deployment changes before
any subsequent reconciliation. The NUC play also retains its pre-change
Caddyfile for recovery if the internal route itself needs restoration.
