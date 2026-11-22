# Controlled follow-up

New independent A/B/A2 with normal fresh boot before A, one-time unlock before B,
normal boot before A2. Existing first-test artifacts remain untouched.
Same engine0.1.47/image, companion services, corpus, seeds, 1024 outputtokens,
50C start threshold, 250W and GPU0/1 only. Three paired samples in A/B; one A2 pair.
Explicit prefill8192, layer split24, expert-cache4600, adapt-every4.
Actual startup cache counts MUST equal6885/5246 and no automatic prefill plan.
GPU1 cache remains automatically sized: matching actual slots is a validity gate.
OS page cache, storage, output trajectories and dynamic clocks remain uncontrolled;
use native file I/O and thermal logs in interpretation, not causal certainty.
Restore exact original launcher and leave unlock disabled at end.
