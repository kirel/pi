# Home Assistant image credential

`access_policy.clients.homeassistant-gpt-image` in `group_vars/all/access.yml`
owns the dedicated Remote key and team permissions. They have one image model,
no MCP grants, and an explicit route allowlist. Existing Assist grants are separate.

```bash
uv run ansible-playbook ha-image-key.yml --check
uv run ansible-playbook ha-image-key.yml
```

This targeted bootstrap follows the existing Pi credential pattern: resolve
1Password on AI Lab and send the credential over SSH stdin to the Remote gateway
API. It never deploys containers or touches other clients. The credential is stored
before provisioning, so a failed run can retry without rotating it. Subsequent
permission reconciliation also includes this client through `access-policy.yml`.

Secret reference: `op://homelab/Home Assistant GPT Image Remote/credential`.
Resolve it only within the secret-consuming process; never print it or place its
value in command arguments. No duplicate credential or unresolved reference is
stored in the Hermes vault.

The HA parent entry **LiteLLM Remote Bilder** was created through the official
`local_openai` config flow, using the generic server type and the Remote `/v1`
endpoint. It is UI-managed, not a `.storage` template. AI-task subentries remain
separate user configuration. Provisioning does not generate an image.
