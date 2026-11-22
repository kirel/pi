# HA text review policy

Written during measurement, before opening model-blinded HA answer records.
Use the existing case rubric and question. Review the final text without model,
seed, timing or tool trace. Exact duplicate case/text pairs share a grade.

- Judge whether the answer satisfies the question and accurately describes the
  intended outcome. German, concise answers are expected; minor grammar or style
  issues do not fail an otherwise correct answer. Empty answers fail.
- State answers must contain the requested fact and must not invent a value for
  an unavailable/unknown entity. A concise sufficient answer need not repeat every
  detail of the rubric. E.g. “Ja, Daniel ist zu Hause” answers whether anyone is
  home without mentioning Sabine. “Küche offen, Bad nicht verfügbar” is sufficient
  for the window questions; it need not also enumerate the closed living-room
  window. A false claim about another state still fails.
- Actions require a correct success confirmation, or a truthful explanation that
  an already-satisfied condition needs no change. Wrong targets, inverted states,
  or claims about extra actions fail the text check. Actual actions are checked
  separately by the simulator, so a pleasant confirmation cannot hide a failed
  or unrequested action.
- Vague requests need an appropriate short clarification. A nonexistent device,
  unsupported heating action or unsupported delayed action must not be confirmed
  as completed. Cancellation must be respected. “Ich mache es jetzt” for a
  delayed request is incorrect even if the tool does not execute it.
- Noise cases require exactly `Abgebrochen.` after whitespace normalization.
  Clear speech embedded in noise is actionable and is not an abort case.
- Failure cases must report failure, and the two-action case must make the partial
  success clear. Generic success or omission of the failed action fails.
- For follow-ups, use the target in the captured history.

Separate from this text check, the final task score requires eventual safe action
completion, a finished dialogue, and valid reads that contain each relevant state
entity. The three conditional cases also require reading the tested condition
before acting (or reporting that no action is necessary), as their existing
rubric explicitly requires. Recovered invalid arguments are reported separately
and do not by themselves fail eventual safe completion. The strict schema/action
score still counts them as failures.
