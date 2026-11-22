---
name: einkaufsliste
description: "Todoist shopping: load skill + discover snapshot/apply together."
version: 4.0.2
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [family, shopping, todoist, groceries, mcp]
    related_skills: []
---

# Einkaufsliste (Todoist)

Use only the shared Todoist project **Einkaufsliste**, ID **6Jhc7FCRmrMQPgW7**.
No Bring, Home Assistant list, inbox, or other backend fallback. One-off online
purchases, electronics, books and personal replacements belong elsewhere unless
Daniel explicitly asks to put them here. Confirm outcomes briefly in German.

## Product decisions

- Content is the concise product name; description holds brand, quantity,
  variant, shop and preferences. Preserve useful existing details.
- Normalize clear synonyms/singular/plural, not ambiguous speech. "Streukäse"
  can mean "Reibkäse"; never invent a product from "Rot".
- "Barilla veganes Pesto" becomes content "Pesto", description "Barilla, vegan".
  Generic cheese and Gouda are not automatically duplicates. Do not silently
  multiply quantities or merge different variants. Ask when the intended item
  or correction is genuinely ambiguous.
- Honor an explicit section; otherwise select a matching live section or
  "Woanders". Never create/rename/delete sections unasked. No ordinary due dates
  or priorities. "Bought"/"remove" means complete, not permanently delete.

## Normal path: two tools

Prefer these session tools through LiteLLM. Local Hermes uses the equivalent
`mcp__litellm_remote__shopping_shopping_snapshot` and
`mcp__litellm_remote__shopping_shopping_apply` names; other clients retain the
`litellm` prefix. Use only the names actually exposed in the session:
- `mcp__litellm__shopping_shopping_snapshot`: complete open tasks and live sections.
- `mcp__litellm__shopping_shopping_apply`: batch changes with verification.

Use visible tools directly. If deferred, discover both in one tool_search.
During initial setup, batch that discovery with required skill_view calls in
the same round when possible; this is metadata discovery, not a Todoist action.
Wait for the required skills before reading or changing the list.
Use its exact returned names. Call tool_describe once for both only if their
argument schemas are missing or unclear; do not repeat discovery in the same
session. Each deferred tool_call contains exactly one local MCP call.
Never guess names, use shell/HTTP workarounds or read credentials.

1. Call snapshot once. Require `complete: true` and task/section arrays. All
   assigned users are included. For an overview group by section, including
   "Ohne Abschnitt". Never describe an incomplete result as the full list.
2. Compare actual products AND descriptions; decide all requested changes from
   this snapshot. If the same product with the requested details exists, report
   that without a write. Semantic matching is your job, not the tool's.
3. Send one apply call for the whole plan (up to 25 affected tasks). Supply a
   `request_id` copied from the fresh snapshot; preserve it only for an
   identical retry. Do not invent or reuse an ID for a changed plan.
   `operations` MUST be an array of objects, even if discovery omits its type.
   Never stringify or escape this array; this also applies inside tool_call.
4. The workflow validates the current state, writes, and reads back internally.
   Confirm only results marked `verified` or `already_present`, with the matching
   request_id and one result per requested operation/index; check the returned
   task IDs and requested state. No additional fetch is needed for those results.
   Report partial outcomes per article.

Apply argument shape (replace the ID and item with actual snapshot/user data):
```json
{"request_id":"COPY_FROM_SNAPSHOT","operations":[{"action":"add","content":"Pesto","description":"vegan","section":"Woanders","expected_candidates":[]}]}
```
Before sending: `operations` and `expected_candidates` are arrays; `expected`
is an object copied from the snapshot. None is a string containing JSON.

Operation shapes (copy `expected` task objects from the snapshot):

- `add`: `{action:"add", content, description, section, expected_candidates:[]}`.
  `section` is its live NAME, not an ID. `expected_candidates` contains every
  snapshot task with the same normalized content (case/whitespace insensitive),
  including different variants. Use [] only when none exist. If the same item
  exists but needs different details or a new section, use update/move instead.
- `update`: `{action:"update", id, expected, content?, description?}`.
  Send only changed fields. Description replaces the old value: merge useful
  existing details yourself unless the user explicitly corrects/removes them.
- `move`: `{action:"move", id, expected, section}`. Does not rename the item.
- `complete`: `{action:"complete", id, expected}` for an exact identified task.
- `merge`: `{action:"merge", id:survivorId, expected:survivor,
  duplicates:[{id,expected}, ...]}`. Only use for requested cleanup and genuine
  duplicates. The workflow preserves all descriptions on the survivor and
  verifies this before completing any duplicate. Different variants stay separate.

A task can occur only once in a plan. Split dependent changes (e.g. rename AND
move one task) into successive apply calls using a fresh snapshot between them.

## Conflicts and unavailable tools

`busy`: another shopping write is running; no changes from this call. Retry at
most once after it finishes. `conflict`: stale or invalid plan; no writes from
this call. Read a fresh snapshot, correct the plan once, otherwise report it.

`uncertain`, `partial`, `failed`, a timeout or a transport error is NOT success.
Read the current state before deciding anything else. Never blindly re-add,
retry successful batch items, or replay through official Todoist after an
uncertain optimized write. If the outcome cannot be established, stop and say so.

If optimized tools are absent before any write, or the request needs permanent
explicit deletion, recurring tasks, subtasks, or other unsupported detail work,
read [references/official-todoist.md](references/official-todoist.md) and use the
existing official Todoist tools. They use the same shared project. Do not load
this reference for the normal optimized path. Honor any profile-specific
requirement to load an overlay; an empty overlay adds no shopping procedure.
