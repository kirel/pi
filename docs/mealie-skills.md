# Deployment-selected Mealie skills

`mealie-skills.yml` installs one `mealie` skill per runtime from the existing
agent-skills checkout's `deployments/mealie/{local,hausfee}/SKILL.md` (Hausfee and Bare Metal use
the same `hausfee` source).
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
| Hetzner user gateway, UID 1000 | `/home/daniel/.hermes/skills/mealie/SKILL.md` | 26 native Better-Mealie tools; schema hash matches Hausfee; recipe and plan reads passed |

Local's skill contains only its verified recipe/category/tag reads and plan
management tools, with no recipe mutation workflow, alternate backend, bot-role
matrix or publication instructions. Both full profiles use the identical Better-Mealie household workflow. Long Better-Mealie names can be truncated and hashed: discover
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


Bare Metal rollout: `mealie-mcp-trial.yml --tags grant-baremetal` adds the existing
trial capability only to its existing key/team. `mealie-baremetal.yml` hides the
legacy upstream tool prefix through native `tools.exclude: ["mealie-*"]`, preserving
other tools and the connection's credential reference. Its central discovery
projection also excludes the old server. Neither Local nor Sabine is migrated.

The earlier failed Bare Metal probe used the stale `.venv` without the MCP SDK.
The real user service runs the managed Python launcher with `hermes_bootstrap`.
Fresh tests must use that bootstrap and native profile secret hydration; expanding
credential placeholders with `os.environ` alone can leave a literal header and
produce a misleading 401. Native hydration gave initialize HTTP 200 without any
credential change. There was no demonstrated need to rotate a key or install an SDK.

Final readback: both full agents expose 26 identical native Mealie schemas;
Bare Metal's effective full local selection exposes zero legacy Mealie tools.
Both installed skills match the same source hash. Local retains its 12-tool set.
The attempted native gateway hot reload returned `mcp_servers_unavailable`; no
service restart followed. Fresh native registration is verified, but a pre-existing
chat's tool snapshot is not. Use a new normal turn/session and verify its tools
before relying on the cutover inside that chat.
