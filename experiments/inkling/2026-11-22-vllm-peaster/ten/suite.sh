#!/bin/bash
set -eu
arm=$1
case "$arm" in
q) model=Qwen3.8-27B-Instruct-AutoRound-vLLM;;
n) model=Inkling-2-Mini;;
v) model=inkling-2-mini;;
esac
net=container:llama-swap;url=http://127.0.0.1:8080/v1
if [[ "$arm" = v ]]; then net=container:peaster-inkling-probe;url=http://127.0.0.1:8000/v1; fi
for group in base hard; do
 dir="$PWD/ten/$arm"; tasks=edit,retrieval
 if [[ "$group" = hard ]]; then dir="$PWD/ten/hard/$arm";tasks=accounts,schedule,policy,telemetry; fi
 docker run --rm --name inkling-hermes-ten --cap-drop ALL --security-opt no-new-privileges --network "$net" -e BENCH_TASKS="$tasks" -v "$dir:/bench" -v "$PWD/ten/hard/files:/inputs:ro" --tmpfs /state --entrypoint python hermes-agent-supervisor:latest /bench/agent_bench.py "$arm" "$url" "$model" >"ten/$arm-$group.log" 2>&1
done
