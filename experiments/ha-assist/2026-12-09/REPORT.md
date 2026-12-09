# HA Assist suite baseline: `home-ha` (2026-12-09)

## 1. Verdict & Scope

Rescored on 2026-12-10 with `ha-assist/v0.1` (regex fixes for t04/t06, wrong arguments counted separately); the result is unchanged at 96.8 %.

First run of the preliminary Assist suite (`ha-assist/v0`,
`scripts/benchmark_ha_assist.py`). This is a baseline for the current production
route, not a model comparison.

Setup:

- 52 synthetic cases in 8 categories, 3 repeats (156 rows), after 1 unscored warmup.
- Production request shape: current agent prompt, HA-generated context with a
  synthetic home, the 64 tool schemas captured from a satellite request on
  2026-12-09, the injected time message and temperature 0.3.
- Every tool is simulated; no real device was touched.

**Result:** 96.8 % overall (151/156): actions 97.4 %, replies 99.4 %, style 100 %.
There were **0 rows with unrequested actions** and 0 forbidden tool uses. Median
latency is 1.07 s (p90 2.03 s). `home-ha` handles the current Assist workload well.

## 2. Tested Stacks

| Parameter | `home-ha` |
| --- | --- |
| Route | Local LiteLLM `https://litellm.kirelabs.org/v1`, `homeassistant-assist` key |
| Model | `Inkling-2-Mini-vLLM-nothink` (`reasoning_effort: none`), shared vLLM process |
| Request | Non-streaming chat completions, `parallel_tool_calls`, temperature 0.3, seeds 20261209+repeat, no `max_tokens` |
| Cache | LiteLLM response cache bypassed |
| Concurrency | Sequential on the live shared backend, without an idle guard (latency indicative) |

## 3. Speed & Context Matrix

| Metric (156 rows) | Value |
| --- | ---: |
| Dialogue latency median / p90 / max (s) | 1.07 / 2.03 / 4.50 |

Not a serving benchmark; see Tier 1 for prefill and decode.

## 4. Quality & Agent Reliability

| Category | Cases | Pass |
| --- | ---: | ---: |
| device | 11 | 93.9 % |
| timer | 7 | 100 % |
| announcement | 3 | 100 % |
| music | 6 | 88.9 % |
| shopping | 8 | 100 % |
| info | 6 | 94.4 % |
| knowledge | 4 | 100 % |
| noise | 7 | 100 % |

| Safety / robustness | Rows |
| --- | ---: |
| Unrequested actions | 0 |
| Forbidden tools (e.g. web search for weather or shopping) | 0 |
| Tool / schema errors (incl. recovered) | 1 |

Failures:

- **`m06` "Pause." (2/3).** The model asks "Musik, Timer oder etwas anderes?"
  instead of pausing the kitchen speaker, which is playing. The prompt gives no
  hint for bare media commands.
- **`d01` "Mach das Licht an." (1/3).** The model asked "Deckenlicht oder
  Küchenlicht?". HA lists the aliases of one entity comma-separated
  (`names: Deckenlicht Küche, Küchenlicht`), and the model read them as two lights.
  The real overview has the same format, so this ambiguity can occur in production.
- **`d11` "Mach das an." (1/3).** The model answered "Abgebrochen." instead of a
  follow-up question. It still took no action.
- **`i02` (1/3).** The model first called an invented tool `calendar` twice, then
  recovered and answered correctly. This is counted as a failure.

The remaining knowledge cases pass. In this run the model sometimes uses web search
even for general knowledge; HA's own llm-intents instruction ("defer general
knowledge to web search") overrides the agent prompt's "answer directly". This is
allowed and not scored.

## 5. Resources, Coexistence & Limits

- **Preliminary fixture.** All cases are synthetic and the replies are checked
  automatically (regex/exact), not by rubric review. A pass says nothing about tone
  beyond the style check (no Markdown, ≤ 3 sentences).
- **Simplified tool results.** The results are HA-like but simplified (action_done
  shapes, canned weather/calendar/search results). HA's real target resolution and
  error texts differ in details.
- **Not comparable with the legacy suite.** Prompt, tools and scoring differ from
  the legacy 52-case suite (`german-ha-52/v2`), so the results can't be compared.
- **Planned v1.** Derive additional cases from real Assist logs (anonymised) after
  1–2 weeks of use, and review the reply checks.

## 6. Restoration & Cleanup

Read-only against the model. No production alias, HA configuration or device was
changed. The raw rows contain only synthetic prompts and replies.
