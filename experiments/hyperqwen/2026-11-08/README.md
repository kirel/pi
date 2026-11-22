# Qwen 27B / HyperQwen experiment, 2026-11-08

Execution status is in `STATUS.md`; the final interpretation belongs in `report.md` once measurements and restoration finish. `tables.md`, JSON and CSV summaries are generated from actual JSONL, never from estimated scaling.

## Measurement protocol

- Production: Frozenlock AutoRound checkpoint, stock vLLM 0.32.0 plus pinned club-3090 runtime patches; TP2, both RTX 3090s at their existing 250 W limits. Driver, P2P and firmware unchanged. Embedding/ASR/TTS remained resident; GPU2 was excluded from inference.
- HyperQwen source commit and all HF revisions are in `candidate-manifest.json`. The official image pull stalled, so the tested image was built from the existing vLLM image using the supplied Dockerfiles. Used upstream components: patch series, KVarN installation, pth-flash-attn and pinned XGrammar. KVarN/FA2/LSA were not selected for measured profiles.
- This is **stack versus stack**. HyperQwen's prepared composite changes weight packaging, lm_head/MTP quantization, embedding quantization, recurrent-state precision and KV format. The unchanged Frozenlock checkpoint fails upstream's head/embedding preparation checks; it was not GPU-benchmarked under HyperQwen.
- Microbenchmark requests include system prompt and tool definitions; the server's usage supplies actual tokenizer counts. The saved synthetic corpus and payload hashes make requests reproducible. `cold` uses a distinct prefix nonce; `reuse` repeats the request; `multiturn` appends a fixed synthetic assistant/user exchange. These controlled exchanges are distinct from the real tool executions below.
- Main sampling matches aliases: thinking/low = temperature 1.0, top_p .95; nothink = .7/.8; presence penalty 1.5. Top-k is 20 in both checkpoints' generation configs. Seeds are fixed by repeat. The initial greedy matrix remains a separately labeled supplemental control/capacity run.
- Main cells: three repeats at 4K/16K/32K. C1 is primary; C3 is secondary at 16K/32K. Supplemental C1: 64K three repeats, 128K/240K one repeat per thinking mode. No C3 results are claimed above 32K.
- Micro output budget is 256 tokens. Many responses, especially thinking-on, hit that bound; these are throughput probes, not completed-answer quality tests. Usage separates reasoning/non-reasoning tokens where supplied.
- Client TTFT is time to the first content or reasoning delta. Engine request-prefill/decode rates come from Prometheus counters and histogram sums. Prefill excludes prefix-hit tokens. They are **not pure kernel timings**. C3 rates use summed request times, not aggregate GPU throughput. Client stream TPOT is effective stream timing; speculative SSE chunks can contain several tokens.
- Native runs use the existing Local Hermes image and `AIAgent`, the native `hermes-cli` catalog, actual file/terminal execution, and the normal HTTPS LiteLLM Responses frontend. Core code hashes and tool-definition hashes are recorded. Each repeat starts in a disposable fixture and fresh session, with identical initial instructions, tool definitions, model aliases and container paths across arms. Follow-ups use the genuinely generated conversation/tool history.
- Native isolation excludes personal SOUL/memory, disables compaction/side reviews and blocks all nonlocal/persistent tools before dispatch. Main sessions and gateways are untouched. The native limit is 10 model iterations and 2,048 output tokens per call; the profile context matches Local's 131,072 setting. These controls differ from an unrestricted personal session.
- Full-response caching is disabled only for benchmark routes/requests. SQL metadata checks cache-hit status and actual request token counts without reading personal prompts. Prefix caching remains enabled. Native timings sum the two real `run_conversation` calls, including Hermes, proxy, retries and tool time; fixture creation, agent construction and offline grading are outside that sum.
- Native quality checks cover source facts/citations, valid tool argument schemas, four actually executed unit tests, ledger values/citation/arithmetic, completed-turn flags and protected fixture hashes. Additional isolated offline checks cover rounding and both discount-range boundaries. Non-reasoning native output counts also contain tool-call JSON; answer-only token counts are not inferred from them.

## Executables and reproduction

`bench.py` uses only the standard library. Run it on the inference host against an **already running** selected backend. It never starts/stops a service. Use a fresh output directory and the same corpus on both arms:

```bash
python3 bench.py --root "$HQ_RUN" --url "$BASELINE_URL" --arm prepare --prepare
python3 bench.py --root "$HQ_RUN" --url "$BASELINE_URL" --arm baseline-production-main \
  --lengths 4096,16384,32768 --sampling production
python3 bench.py --root "$HQ_RUN" --url "$CANDIDATE_URL" --arm candidate-fast \
  --lengths 4096,16384,32768 --sampling production
python3 bench.py --root "$HQ_RUN" --url "$BASELINE_URL" --arm baseline --sampling greedy
python3 bench.py --root "$HQ_RUN" --url "$CANDIDATE_LONG_URL" --arm candidate-long \
  --lengths 65536,131072,245760 --sampling greedy
python3 bench.py --root "$HQ_RUN" --url "$CANDIDATE_LONG_URL" --arm candidate-long-production-main \
  --lengths 16384 --sampling production
```

`HQ_RUN`, URLs and pinned launch commands must be set for the selected isolated run. Main-context measurements on the existing production service require an idle backend. Do not reuse old native state directories for a new comparison.

The baseline registry digest is in `baseline-manifest.json`. The build chain was:

```bash
docker tag vllm/vllm-openai@sha256:befccf0e7e4089aa23926bb6f887a85c0d46c2a99e6de5c5ffdf5cb7957c5b34 local/hyperqwen-baseline:20261108
docker build -f Dockerfile.candidate -t local/hyperqwen-bench:6ab9bd0 "$HQ_BUILD_CONTEXT"
docker build -f Dockerfile.pthfa -t local/hyperqwen-bench-pthfa:6ab9bd0 "$HQ_BUILD_CONTEXT"
docker build -f Dockerfile.xgrammar -t local/hyperqwen-bench-full:6ab9bd0 "$HQ_BUILD_CONTEXT"
```

`HQ_BUILD_CONTEXT/source` is HyperQwen at the exact manifest commit, without `.git`. Staging used HF `snapshot_download(..., revision=<manifest SHA>)`; the fast-variant snapshot was cached at its pinned SHA and its `refs/main` pointed there before upstream CPU preparation ran with `HF_HUB_OFFLINE=1`. `prepare_candidate.py` records the preparation command. Model files are mounted read-only for serving.

`candidate.py` saves exact Docker commands for each tested profile on the inference host. `routes.py` creates two benchmark-only model aliases and a key scoped to those aliases, and can retarget only those aliases. `agent_bench.py` is the native workload runner, launched by `run_agents.py`; credentials enter through a pipe, not argv or captured payload headers. The direct Fast/native attempt and the Long/Chat-bridge attempt have separate raw files and state directories. The baseline harness source is archived separately because the candidate runner adds task-selection support without changing the measured task texts.

`phase.py` and `restore.py` are the dated lifecycle controller and independent watchdog for this host. Queue modes contain this execution's PIDs and are archival, not a generic scheduler. Before any new disruptive run, take a fresh private production snapshot and arm its own restoration watchdog. Never overwrite the private snapshot while a candidate/reservation is active.

Offline checks and summaries:

```bash
python3 test_harness.py
python3 quality_checks.py "$HQ_RUN" --execute  # inference host, after measurements; isolated CPU-only grader
python3 summarize.py "$HQ_RUN"
```

`verify_restore.py` checks image/args/GPU requests, cached model revision, byte-identical LlamaSwap config, neighboring container invariants, original service health, a real embedding request and a fresh normal `home-hermes` Responses call. The normal-route check also requires the restored backend's prompt counter to increase.

## Privacy and preservation

Private restore inspections/config backups and temporary key state remain solely in the mode-0700 inference-host work directory and are excluded from the repository report. Personal conversations were not copied. The usage distribution contains only aggregates. Native prompts, tools, code artifacts and raw outputs are synthetic or nonsecret repository-source fixtures.

No global LiteLLM default, Hermes gateway, driver or unrelated service is changed. Temporary aliases/key and candidate containers are removed on restoration. No commit or push is performed.
