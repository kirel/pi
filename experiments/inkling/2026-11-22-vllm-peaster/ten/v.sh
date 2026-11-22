#!/bin/bash
set -euo pipefail
cd /data/peaster-inkling-5246ccd
exec 9>ten/v-launch.lock
flock -n 9 || exit 0
test ! -s ten/restored.json || exit 0
q=Qwen3.8-27B-Instruct-AutoRound-vLLM
base=http://127.0.0.1:9292
name=peaster-inkling-probe
port=18826
img=local/peaster-inkling:5246ccd
gpu='"device=GPU-c6f73144-d84f-a322-c5c0-32f97393fbbc,GPU-7566fbd0-a6b8-d750-7bb1-360da4feee1c"'
test -s model/mtp.safetensors
test -s model/tokenizer_config.json
docker image inspect "$img" >/dev/null
! docker container inspect "$name" >/dev/null 2>&1 || exit 1
if ss -ltnH "sport = :$port" | grep -q .; then exit 1; fi
curl -fsS "$base/upstream/$q/metrics" | python3 -c 'import re,sys;v=[float(s.split()[-1]) for s in sys.stdin if re.match(r"vllm:num_requests_(running|waiting)\{",s)];assert len(v)>=2 and max(v)==0,v'
python3 /data/ninfer-bench-20261121/check-idle.py
mon=
guard=
id=
cleanup(){
 if [[ -n "$id" ]]; then docker logs "$id" >ten/engine.log 2>&1 || :; docker rm -f "$id" >/dev/null || :; fi
 if [[ -n "$guard" ]]; then kill "$guard" 2>/dev/null || :; fi
 if [[ -n "$mon" ]]; then kill "$mon" 2>/dev/null || :; fi
 python3 /data/ninfer-bench-20261121/verify.py >ten/restored.json
}
trap cleanup EXIT
curl -fsS -X POST "$base/api/models/unload/$q" >/dev/null
nvidia-smi -i 0,1 --query-gpu=timestamp,index,memory.free,power.draw,utilization.gpu --format=csv,noheader,nounits -l 1 >ten/gpu.csv &
mon=$!
mkdir -p cache
id=$(docker run -d --name "$name" --pull never --gpus "$gpu" --shm-size 3g --security-opt=no-new-privileges --cap-drop ALL -p "127.0.0.1:$port:8000" -v "$PWD/model:/model:ro" -v "$PWD/cache:/root/.cache" -e HF_HUB_OFFLINE=1 -e VLLM_NO_USAGE_STATS=1 -e DO_NOT_TRACK=1 -e NCCL_CUMEM_ENABLE=0 -e NCCL_P2P_DISABLE=1 -e OMP_NUM_THREADS=1 -e PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512 "$img" --model /model --served-model-name inkling-2-mini --tensor-parallel-size 2 --disable-custom-all-reduce --max-model-len 65536 --max-num-batched-tokens 2048 --max-num-seqs 1 --gpu-memory-utilization 0.75 --limit-mm-per-prompt '{"image":0}' --reasoning-parser inkling --tool-call-parser inkling --enable-auto-tool-choice --no-enable-prefix-caching --speculative-config '{"method":"dspark","num_speculative_tokens":7,"draft_sample_method":"probabilistic"}')
(while sleep 3; do if docker ps --format '{{.Names}}' | grep -Fxq "$q"; then echo "Qwen requested, ending test"; docker stop -t 2 "$id" >/dev/null; break; fi; done) &
guard=$!
for i in $(seq 1 300); do
 if curl -fsS --max-time 2 "http://127.0.0.1:$port/health" >/dev/null 2>&1; then break; fi
 test "$(docker inspect --format '{{.State.Running}}' "$id")" = true || exit 2
 sleep 3
done
curl -fsS "http://127.0.0.1:$port/v1/models" >ten/models.json
python3 ten/compare.py v
bash ten/suite.sh v
