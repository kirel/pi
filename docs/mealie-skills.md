# Deployment-selected Mealie skills

`mealie-skills.yml` installs one `mealie` skill per runtime from the existing
agent-skills checkout's `deployments/mealie/{local,hausfee,baremetal}/SKILL.md`.
The deployment directory is outside the shared `skills/` search tree. The installed
profile skill is independent of shared repository mounts. No restart is required.

The native `skills.disabled` list hides `essensplan`, `recipe-research-workflows`
and `rezept-skill` only in these three profiles. Shared files remain available to
other consumers. The Docker owning overrides retain these exclusions on redeploy;
the narrow playbook owns the corresponding Bare Metal skill-only configuration.
It preserves unrelated disabled names and all other configuration.

| Runtime | Installed origin | Backend / evidence |
| --- | --- | --- |
| AI-PC `hermes-local`, UID 10000 | `/opt/data/skills/mealie/SKILL.md` | 12 native legacy tools; recipe and plan reads passed; recipe mutation tools absent |
| `hermes-multipurpose`, UID 10000 | `/opt/data/skills/mealie/SKILL.md` | 26 native Better-Mealie household tools; recipe and plan reads passed |
| Hetzner user gateway, UID 1000 | `/home/daniel/.hermes/skills/mealie/SKILL.md` | Legacy workflow; independent native probe did not register Mealie tools, so backend read/write remains unverified |

Local's skill contains only its verified recipe/category/tag reads and plan
management tools, with no recipe mutation workflow, alternate backend, bot-role
matrix or publication instructions. Full profiles have their own tool-specific
household workflow. Long Better-Mealie names can be truncated and hashed: discover
the registered name instead of constructing it. URL image import does not establish
binary upload. No arbitrary path upload or administrative tools were enabled.

Verification: run `hermes skills list --enabled-only` in the actual runtime and
inspect the native resolved skill catalog. Expect exactly one unique `mealie`,
no enabled instances of the three superseded skills, and the installed file hash
matching its deployment source. Plain `hermes skills list` is an administrative
inventory and intentionally also lists disabled skills. The native agent-facing
catalog excludes them. The file hash and resolved path matter more than mount
presence; Bare Metal also scans `~/.agents/skills`, while Hausfee has a household
mount not represented in its external_dirs list.

This change does not alter gateway grants, migrate MCP backends, modify recipes or
restart sessions. No write fixture was exercised; positive write execution is not
claimed. Existing agents may retain an already-built prompt until the next normal
agent/session rebuild; no active turn was interrupted to force prompt replacement.

Apply and idempotence check:

```sh
uv run ansible-playbook mealie-skills.yml --check
uv run ansible-playbook mealie-skills.yml
uv run ansible-playbook mealie-skills.yml --check
```
