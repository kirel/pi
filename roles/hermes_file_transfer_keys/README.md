# Hermes container transfer keys

1Password vault `homelab` owns items `hermes-bambu-ssh` and
`hermes-wangp-ssh`, with fields `private_key` and `public_key`.
Bambu was generated fresh; WanGP retains its existing identity.
`files/bootstrap.py` is a one-time AI Lab bootstrap, never a deployment task.

Run `hermes-file-transfer-keys.yml` on AI Lab as Daniel with an inventory
mapping `ailab_ubuntus` to localhost (local connection, ansible_user=daniel).
For example, from a checkout on AI Lab:
`uv run ansible-playbook -i inventory-local hermes-file-transfer-keys.yml`.
The controller must be AI Lab, where `op-sa` is authenticated; it needs
existing SSH access to `daniel@100.82.91.51`. Do not run with verbosity or diff.

The role resolves secrets on AI Lab, validates the public/private pair, and
streams each private key to Hetzner over SSH. Atomic replacement preserves
0600 permissions and ownership by Daniel. Public identities are installed by
the Bambu and WanGP roles, preserving unrelated authorized keys.
Normal service-role runs also reconcile their respective public identity.
No container restart is required.

Hermes identities are `/home/daniel/.ssh/id_ed25519_bambu_hermes` and
`/home/daniel/.ssh/id_ed25519_wangp_hermes`.
Connect as `daniel@192.168.50.10` from Hermes.
Forced commands enter `bambu-printer-mcp-1` or `wan2gp`;
they permit arbitrary commands inside that container, with SSH forwarding
and PTY disabled by `restrict`.

Example from Hermes:
```sh
ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_bambu_hermes daniel@192.168.50.10 'ls -la /jobs && id'
ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_bambu_hermes daniel@192.168.50.10 'cat > /jobs/model.stl' < model.stl
ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_wangp_hermes daniel@192.168.50.10 'echo ok'
```

Bambu MCP and OrcaSlicer share the existing jobs bind mount. MCP runs as
1000:1000, matching the GUI user; no world-writable permissions are needed.
