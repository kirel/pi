# Shopping sorter baseline: `home-shopping` (2026-12-09)

## 1. Verdict & Scope

Task-suite baseline for the n8n background sorter (`docs/shopping-rules-sorter.md`),
not a model comparison. It covers no tiers, serving matrix or HA suite. The suite
sends the production request (`scripts/shopping/sort_prompt.py`, protocol
`shopping-sort/v2`) for 41 synthetic items: 21 rule-driven and 20 general-knowledge
items. It uses production batch size 4, 3 repeats, and a shuffled order (seed 20261209).

**Result:** 96.7 % overall, **100 % on household rules**, 93.3 % on general
knowledge, with no missing assignments or request errors. `home-shopping` is fit
for the asynchronous sorter.

The benchmark found two production defects, both fixed and redeployed to n8n before the final run:

- **Omitted assignments.** The schema allowed a shorter `assignments` array.
  2 of 33 v1 requests dropped items (8/123 rows). With 8-item batches this rose to
  8 omissions in 18 requests. In v2 the schema sets `minItems`/`maxItems` to the batch
  size, and vLLM enforces it: a prompt that explicitly asked for omissions still
  returned every item.
- **Unbounded batch size.** A 41-item request returned unparseable content, since
  reasoning takes up to 4.4k tokens for four items and `max_tokens` is 6000. The Pick
  node now takes at most `MAX_ITEMS = 4` items per run; the rest waits for the next run.

## 2. Tested Stacks

| Parameter | `home-shopping` |
| --- | --- |
| Route | Local LiteLLM `https://litellm.kirelabs.org/v1`, n8n-shopping key |
| Model | `Inkling-2-Mini-vLLM-high` (same vLLM process as `home-hermes`) |
| Reasoning | `chat_template_kwargs.reasoning_effort: high` |
| Output | Strict `json_schema` (`sortierung`), section enum + `''` |
| Cache | LiteLLM response cache bypassed (`cache.no-cache`) |
| Concurrency | Sequential, live shared backend (no idle guard; latency indicative only) |

## 3. Speed & Context Matrix

| Metric (n = 33 requests) | Value |
| --- | ---: |
| Latency median / p90 / max (s) | 5.57 / 15.84 / 21.59 |
| Completion tokens median (incl. reasoning) | 966 |
| Prompt tokens per request | 746–841 |

## 4. Quality & Agent Reliability

| Run | Protocol | Batch | Overall | Rules | General | Missing | Stable cases |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `home-shopping/` (canonical) | v2 | 4 | 119/123 (96.7 %) | 63/63 | 56/60 | 0 | 39/41 |
| `v1-b4/` | v1 | 4 | 113/123 (91.9 %) | 58/63 | 55/60 | 8 | 33/41 |
| `v1-b8/` | v1 | 8 | 112/123 (91.1 %) | 59/63 | 53/60 | 8 | 31/41 |

In v1, all rule-case failures were omissions, not wrong sections.

The remaining v2 errors:

- **Gummibärchen → Woanders (3/3).** "Schneksel" is a household word the model
  can't map to sweets. This needs a rule (e.g. "Süßigkeiten und Knabberzeug kommen
  in Schneksel") or a matching example among the already sorted items.
- **Teelichter → Woanders (1/3).** Accepted answers are Ikea, Haushalt or DM.

## 5. Resources, Coexistence & Limits

- Synthetic items only. Sections and rules mirror the live list on 2026-12-09; the
  examples are synthetic, while production sends up to 60 real sorted items as
  examples. Accuracy against real backlog is therefore not measured.
- Each case has a single item/accept-list. Ambiguous items accept several sections.
- The run used the live shared vLLM backend, so latency is not an engine measurement.
- `v1-b8` ran before the cache bypass. 3 of its 18 requests were one-item tail batches
  answered from LiteLLM's cache (≈0.01 s), identical to those of an earlier,
  discarded run. The other 15 reached the model.

## 6. Restoration & Cleanup

Read-only against the model. No Todoist, n8n data or production alias was touched
by the benchmark. The sorter fixes above were deployed deliberately via
`scripts/shopping/deploy_rules_sorter.py`.

Rerun for another alias:

```bash
LITELLM_API_KEY=... uv run python scripts/benchmark_shopping_sort.py \
  --model <alias> --out experiments/shopping-sort/<date>/<alias>
```
