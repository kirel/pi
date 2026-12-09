#!/usr/bin/env python3
"""Standardized local LLM benchmark runner for ailab-ubuntu.

Implements Tier 1 (Screening), Tier 2 (Decision: simulated 52-case German HA +
disposable Hermes AIAgent via local LiteLLM), and Tier 3 (Concurrent companion
stress + filled-context needle) from docs/local-model-benchmarks.md.

Never prints or persists API keys, never mutates live Hermes gateway state or
production aliases, and restores the explicitly selected baseline profile.
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures as cf
import csv
import hashlib
import json
import math
import os
import statistics
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import benchmark_ha_tool_quality as ha_bench
import benchmark_qwen_serving as serving

LLAMASWAP = "http://127.0.0.1:9292"
LITELLM_URL = "https://litellm.kirelabs.org/v1"

DEFAULT_PROFILES: dict[str, dict[str, Any]] = {
    "inkling": {
        "llamaswap_model": "Inkling-2-Mini-vLLM",
        "litellm_low_model": "home-hermes",
        "litellm_none_model": "home-hermes",
        "ctk_low": {"reasoning_effort": "low"},
        "ctk_none": {"reasoning_effort": "none"},
        "ha_sampling_low": {"temperature": 1.0, "top_p": 1.0},
        "ha_sampling_none": {"temperature": 1.0, "top_p": 1.0},
        "max_context": 131072,
    },
    "hyperqwen": {
        "llamaswap_model": "Qwen3.8-27B-Instruct-AutoRound-vLLM",
        "litellm_low_model": "Qwen3.8-27B-Instruct-AutoRound-vLLM",
        "litellm_none_model": "Qwen3.8-27B-Instruct-AutoRound-vLLM-nothink",
        "ctk_low": {"enable_thinking": True, "reasoning_effort": "low"},
        "ctk_none": {"enable_thinking": False},
        "ha_sampling_low": {"temperature": 1.0, "top_p": 0.95},
        "ha_sampling_none": {"temperature": 0.7, "top_p": 0.8, "presence_penalty": 1.5},
        "max_context": 262136,
    },
}

PROTOCOLS = {
    "speed": "local-serving-token-budget/v2",
    "smoke": "litellm-real-path/v2",
    "ha": "german-ha-52/v2",
    "agent": "hermes-two-turn-full-response/v3",
    "concurrency": "warm-16k-c3-128/v1",
}


def write_manifest(out_dir: Path, profiles: dict, stages: set[str], fixtures: Path,
                   source_dir: Path, ha_seed: int, references: list[str], quality_max_tokens: int = 32768):
    """Record reproducible inputs; never silently mix protocols on resume."""
    inputs = {}
    for label, root in (("fixtures", fixtures), ("agent_source", source_dir)):
        if root.exists():
            inputs[label] = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
                             for f in sorted(root.rglob("*")) if f.is_file()}
    scripts = ("benchmark_local_model.py", "benchmark_ha_tool_quality.py",
               "benchmark_hermes_agent.py", "benchmark_qwen_serving.py",
               "benchmark_summarize.py")
    manifest = {
        "schema_version": 1,
        "protocols": {stage: PROTOCOLS[stage] for stage in sorted(stages)},
        "profiles": profiles,
        "ha_seed": ha_seed,
        "quality_max_tokens": quality_max_tokens,
        "fixture_sha256": inputs,
        "harness_sha256": {name: hashlib.sha256((SCRIPT_DIR / name).read_bytes()).hexdigest()
                           for name in scripts if (SCRIPT_DIR / name).exists()},
        "reference_runs": references,
        "runtime_evidence": {arm: f"{arm}-snapshot.json" for arm in profiles},
        "outcomes": "Read raw stage results and restoration.json; a manifest is not a pass claim.",
    }
    path = out_dir / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != manifest:
        raise RuntimeError("Benchmark inputs changed; use a fresh output directory instead of mixing runs")
    path.write_text(json.dumps(manifest, indent=2) + "\n")


def http_req(url: str, payload: Any = None, headers: dict[str, str] | None = None, timeout: int = 600):
    hdrs = dict(headers or {})
    data: bytes | None = None
    if payload is not None:
        if isinstance(payload, bytes):
            data = payload
        else:
            data = json.dumps(payload).encode()
            hdrs.setdefault("Content-Type", "application/json")
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdrs), timeout=timeout)


def get_json(url: str, timeout: int = 60) -> Any:
    with http_req(url, timeout=timeout) as r:
        return json.load(r)


def get_hermes_litellm_key() -> str:
    """Read OPENAI_API_KEY from hermes-local env strictly in memory."""
    out = subprocess.check_output(
        ["docker", "inspect", "hermes-local", "--format", "{{json .Config.Env}}"],
        text=True,
    )
    for item in json.loads(out):
        if item.startswith("OPENAI_API_KEY="):
            return item.split("=", 1)[1]
    raise RuntimeError("OPENAI_API_KEY not found in hermes-local environment")


def parse_vllm_metrics(upstream_url: str) -> dict[str, float]:
    wanted = {
        "prompt_tokens_total",
        "generation_tokens_total",
        "prefix_cache_queries_total",
        "prefix_cache_hits_total",
        "request_prefill_time_seconds_sum",
        "request_decode_time_seconds_sum",
        "spec_decode_num_drafts_total",
        "spec_decode_num_draft_tokens_total",
        "spec_decode_num_accepted_tokens_total",
        "num_requests_running",
        "num_requests_waiting",
    }
    try:
        with http_req(upstream_url + "/metrics", timeout=30) as r:
            lines = r.read().decode(errors="replace").splitlines()
    except Exception:
        return {}
    vals: dict[str, float] = {}
    native_names = {
        "requests_processing": "num_requests_running",
        "requests_deferred": "num_requests_waiting",
        "tokens_predicted_total": "generation_tokens_total",
        "prompt_seconds_total": "request_prefill_time_seconds_sum",
        "tokens_predicted_seconds_total": "request_decode_time_seconds_sum",
        "prompt_tokens_cached_total": "prefix_cache_hits_total",
    }
    native = False
    for line in lines:
        if not line or line.startswith("#"):
            continue
        key = line.split("{")[0].split()[0]
        if key.startswith("llamacpp:"):
            native = True
            key = key.removeprefix("llamacpp:")
            key = native_names.get(key, key)
        else:
            key = key.removeprefix("vllm:")
        if key in wanted:
            try:
                vals[key] = vals.get(key, 0.0) + float(line.rsplit(" ", 1)[1])
            except ValueError:
                pass
    if native and "prompt_tokens_total" in vals:
        # vLLM includes cached tokens in its prompt counter; llama.cpp excludes them.
        vals["prompt_tokens_total"] += vals.get("prefix_cache_hits_total", 0.0)
    return vals


def metric_delta(before: dict[str, float], after: dict[str, float]) -> dict[str, float]:
    out: dict[str, float] = {}
    for k in set(before) | set(after):
        if k in ("num_requests_running", "num_requests_waiting"):
            out[k + "_after"] = after.get(k, 0.0)
        else:
            out[k] = round(after.get(k, 0.0) - before.get(k, 0.0), 6)
    return out


def wait_idle(upstream_url: str, timeout_s: int = 30) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        m = parse_vllm_metrics(upstream_url)
        if not m or (m.get("num_requests_running", 0) == 0 and m.get("num_requests_waiting", 0) == 0):
            return True
        time.sleep(0.5)
    return False


def running_models() -> list[dict[str, Any]]:
    return get_json(LLAMASWAP + "/running").get("running", [])


def load_model(model: str) -> dict[str, Any]:
    """Trigger LlamaSwap to load a model and verify readiness."""
    t0 = time.monotonic()
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Antworte nur mit OK."}],
        "max_tokens": 128,
        "temperature": 0,
    }
    with http_req(LLAMASWAP + "/v1/chat/completions", payload, timeout=300) as r:
        resp = json.load(r)
    elapsed = round(time.monotonic() - t0, 2)
    return {
        "model": model,
        "load_call_s": elapsed,
        "content": resp["choices"][0]["message"].get("content"),
        "running": [x["model"] for x in running_models()],
    }


def snapshot_host(model: str | None = None) -> dict[str, Any]:
    containers = subprocess.check_output(
        ["docker", "ps", "--format", "{{.ID}}\t{{.Names}}\t{{.Image}}\t{{.Status}}"],
        text=True,
    ).splitlines()
    neighbor_info = []
    for line in containers:
        cid, name, img, status = line.split("\t", 3)
        rc = subprocess.check_output(
            ["docker", "inspect", name, "--format", "{{.State.StartedAt}}\t{{.RestartCount}}"],
            text=True,
        ).strip().split("\t")
        neighbor_info.append(
            {"id": cid, "name": name, "image": img, "status": status, "started_at": rc[0], "restarts": int(rc[1])}
        )
    gpu_csv = subprocess.check_output(
        [
            "nvidia-smi",
            "--query-gpu=index,name,memory.used,memory.free,memory.total,temperature.gpu,power.draw,clocks_event_reasons.active",
            "--format=csv,noheader",
        ],
        text=True,
    ).splitlines()
    model_inspect = None
    kv_logs: list[str] = []
    if model:
        try:
            insp = json.loads(subprocess.check_output(["docker", "inspect", model], text=True))[0]
            model_inspect = {
                "image": insp["Config"]["Image"],
                "image_id": insp["Image"],
                "cmd": insp["Config"].get("Cmd"),
                "entrypoint": insp["Config"].get("Entrypoint"),
                "started_at": insp["State"].get("StartedAt"),
            }
            logs = subprocess.check_output(["docker", "logs", model], stderr=subprocess.STDOUT, text=True)
            for line in logs.splitlines():
                if any(k in line.lower() for k in ["available kv", "gpu kv cache size", "maximum concurrency", "max_model_len", "speculative"]):
                    kv_logs.append(line.strip())
            kv_logs = kv_logs[:25]
        except Exception as exc:
            model_inspect = {"error": str(exc)}
    return {
        "at": time.time(),
        "running_llamaswap": [x["model"] for x in running_models()],
        "gpu": gpu_csv,
        "model_inspect": model_inspect,
        "kv_logs": kv_logs,
        "neighbors": neighbor_info,
    }


class GpuPoller:
    def __init__(self, csv_path: Path, interval_s: float = 2.0):
        self.csv_path = csv_path
        self.interval_s = interval_s
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=5)

    def _run(self):
        write_header = not self.csv_path.exists()
        with self.csv_path.open("a", newline="") as f:
            w = csv.writer(f)
            if write_header:
                w.writerow(["ts", "gpu", "mem_used_mib", "mem_free_mib", "temp_c", "power_w", "throttle"])
            while not self._stop.is_set():
                try:
                    out = subprocess.check_output(
                        [
                            "nvidia-smi",
                            "--query-gpu=index,memory.used,memory.free,temperature.gpu,power.draw,clocks_event_reasons.active",
                            "--format=csv,noheader,nounits",
                        ],
                        text=True,
                        timeout=5,
                    )
                    ts = round(time.time(), 2)
                    for line in out.strip().splitlines():
                        parts = [p.strip() for p in line.split(",")]
                        if len(parts) >= 6:
                            w.writerow([ts] + parts[:6])
                    f.flush()
                except Exception:
                    pass
                self._stop.wait(self.interval_s)


def make_synthetic_png() -> bytes:
    """Create a 256x128 RGB PNG: solid red left half, solid blue right half."""
    width, height = 256, 128
    rows = []
    left = b"\xdc\x20\x20" * (width // 2)
    right = b"\x20\x40\xdc" * (width // 2)
    row = b"\x00" + left + right
    raw = row * height

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")


def tokenize_count(upstream_url: str, model: str, text: str) -> int:
    with http_req(upstream_url + "/tokenize", {"model": model, "prompt": text, "content": text}, timeout=120) as r:
        result = json.load(r)
        return int(result["count"]) if "count" in result else len(result["tokens"])


def build_exact_text(upstream_url: str, model: str, target_tokens: int, seed: int, needle: str | None = None, needle_frac: float = 0.4) -> tuple[str, int]:
    """Generate deterministic German/numeric synthetic records close to target_tokens."""
    est_lines = max(20, int(target_tokens / 14))
    for _ in range(8):
        lines = [
            f"Datensatz {seed:04d}-{i:05d}: Anlage S{(i * 7 + seed) % 97:02d}, Wert {(i * 131 + seed) % 9973:04d}, Status stabil."
            for i in range(est_lines)
        ]
        if needle:
            pos = max(1, min(len(lines) - 1, int(len(lines) * needle_frac)))
            lines[pos] = needle
        text = "\n".join(lines)
        cnt = tokenize_count(upstream_url, model, text)
        if abs(cnt - target_tokens) <= max(80, int(target_tokens * 0.015)):
            return text, cnt
        est_lines = max(10, int(est_lines * target_tokens / max(cnt, 1)))
    return text, cnt


def ensure_corpus(corpus_path: Path, upstream_url: str, model: str) -> dict[str, Any]:
    if corpus_path.exists():
        return json.loads(corpus_path.read_text())
    cases: list[dict[str, Any]] = []
    for length in (4096, 16384, 65536):
        for rep in range(3):
            seed = 2000 + length + rep
            text, cnt = build_exact_text(upstream_url, model, length, seed)
            cases.append({"kind": "speed", "length": length, "rep": rep, "seed": seed, "ref_tokens": cnt, "text": text})
    text64, cnt64 = build_exact_text(
        upstream_url, model, 64000, 9064,
        needle="ANLAGE SONNENTAU: Das Kennwort lautet KUPFER-8743.",
        needle_frac=0.35,
    )
    text120, cnt120 = build_exact_text(
        upstream_url, model, 118000, 9120,
        needle="ANLAGE NORDSTERN: Das Kennwort lautet SILBER-4192.",
        needle_frac=0.40,
    )
    corpus = {
        "created_with": model,
        "speed_cases": cases,
        "needle_64k": {"length": 64000, "ref_tokens": cnt64, "needle": "KUPFER-8743", "target": "SONNENTAU", "text": text64},
        "needle_120k": {"length": 118000, "ref_tokens": cnt120, "needle": "SILBER-4192", "target": "NORDSTERN", "text": text120},
    }
    corpus_path.write_text(json.dumps(corpus, ensure_ascii=False))
    return corpus


def stream_chat(
    upstream_url: str,
    model: str,
    messages: list[dict[str, Any]],
    ctk: dict[str, Any],
    max_tokens: int,
    reasoning_effort: str,
    temperature: float = 0.0,
) -> dict[str, Any]:
    if not wait_idle(upstream_url, 20):
        raise RuntimeError("Backend still busy; refusing contaminated measurement")
    m_before = parse_vllm_metrics(upstream_url)
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": 1.0,
        "presence_penalty": 0.0,
        "frequency_penalty": 0.0,
        "reasoning_effort": reasoning_effort,
        "chat_template_kwargs": ctk,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    start = time.monotonic()
    first = None
    first_visible = None
    usage = None
    timings = None
    finish_reason = None
    content = ""
    reasoning = ""
    with http_req(upstream_url + "/v1/chat/completions", payload, timeout=600) as resp:
        for raw_line in resp:
            if not raw_line.startswith(b"data: ") or raw_line.strip() == b"data: [DONE]":
                continue
            event = json.loads(raw_line[6:])
            if "error" in event:
                raise RuntimeError(str(event["error"]))
            for choice in event.get("choices", []):
                finish_reason = choice.get("finish_reason") or finish_reason
                delta = choice.get("delta") or {}
                txt = delta.get("content") or ""
                th = delta.get("reasoning_content") or delta.get("reasoning") or ""
                if (first is None and (txt or th)) or (first_visible is None and txt):
                    now = time.monotonic()
                    if first is None:
                        first = now
                    if first_visible is None and txt:
                        first_visible = now
                content += txt
                reasoning += th
            if event.get("usage"):
                usage = event["usage"]
            timings = event.get("timings") or timings
    end = time.monotonic()
    m_after = parse_vllm_metrics(upstream_url)
    md = metric_delta(m_before, m_after)

    prompt_tokens = (usage or {}).get("prompt_tokens", 0)
    comp_tokens = (usage or {}).get("completion_tokens", 0)
    cached_tokens = ((usage or {}).get("prompt_tokens_details") or {}).get("cached_tokens")
    reasoning_tokens = ((usage or {}).get("completion_tokens_details") or {}).get("reasoning_tokens")

    ttft_s = (first - start) if first is not None else None
    first_vis_s = (first_visible - start) if first_visible is not None else None
    decode_s = (end - first) if first is not None and end > first else None
    eff_prefill_tps = (prompt_tokens / ttft_s) if ttft_s and ttft_s > 0 else None
    client_decode_tps = ((comp_tokens - 1) / decode_s) if decode_s and decode_s > 0 and comp_tokens > 1 else None

    eng_prefill_time = md.get("request_prefill_time_seconds_sum", 0.0)
    eng_decode_time = md.get("request_decode_time_seconds_sum", 0.0)
    eng_prompt = md.get("prompt_tokens_total", 0.0)
    eng_cache_hits = md.get("prefix_cache_hits_total", 0.0)
    eng_gen = md.get("generation_tokens_total", 0.0)
    eng_prefill_tps = ((eng_prompt - eng_cache_hits) / eng_prefill_time) if eng_prefill_time > 0 else None
    eng_decode_tps = (eng_gen / eng_decode_time) if eng_decode_time > 0 else None
    if timings:
        eng_prefill_tps = timings.get("prompt_per_second")
        eng_decode_tps = timings.get("predicted_per_second")
        if cached_tokens is None:
            cached_tokens = timings.get("cache_n")

    draft_toks = md.get("spec_decode_num_draft_tokens_total", 0.0)
    acc_toks = md.get("spec_decode_num_accepted_tokens_total", 0.0)
    drafts = md.get("spec_decode_num_drafts_total", 0.0)
    spec_accept_rate = (acc_toks / draft_toks) if draft_toks > 0 else None
    spec_mean_acc = (acc_toks / drafts) if drafts > 0 else None

    external_traffic = bool(eng_prompt > prompt_tokens + 128)

    return {
        "prompt_tokens": prompt_tokens,
        "output_tokens": comp_tokens,
        "cached_tokens": cached_tokens,
        "reasoning_tokens": reasoning_tokens,
        "reasoning_chars": len(reasoning),
        "finish_reason": finish_reason,
        "ttft_s": round(ttft_s, 4) if ttft_s is not None else None,
        "first_visible_s": round(first_vis_s, 4) if first_vis_s is not None else None,
        "elapsed_s": round(end - start, 4),
        "decode_s": round(decode_s, 4) if decode_s is not None else None,
        "eff_prefill_tps": round(eff_prefill_tps, 2) if eff_prefill_tps is not None else None,
        "client_decode_tps": round(client_decode_tps, 2) if client_decode_tps is not None else None,
        "engine_prefill_tps": round(eng_prefill_tps, 2) if eng_prefill_tps is not None else None,
        "engine_decode_tps": round(eng_decode_tps, 2) if eng_decode_tps is not None else None,
        "prefix_cache_hits_delta": eng_cache_hits,
        "spec_accept_rate": round(spec_accept_rate, 4) if spec_accept_rate is not None else None,
        "spec_mean_accepted": round(spec_mean_acc, 3) if spec_mean_acc is not None else None,
        "external_traffic_suspected": external_traffic,
        "answer_preview": content[:200],
        "answer_words": len(content.split()),
        "metrics_delta": md,
        "timings": timings,
    }


def run_tts() -> tuple[bytes, float]:
    t0 = time.monotonic()
    with http_req(
        LLAMASWAP + "/v1/audio/speech",
        {"model": "qwen3-tts", "input": "Das Licht im Wohnzimmer ist eingeschaltet.", "voice": "de-host", "response_format": "wav"},
        timeout=120,
    ) as r:
        wav = r.read()
    assert wav[:4] == b"RIFF" and len(wav) > 1000, f"Invalid WAV ({len(wav)} bytes)"
    return wav, round(time.monotonic() - t0, 3)


def run_asr(wav: bytes) -> tuple[str, float]:
    t0 = time.monotonic()
    b = "local-bench-boundary"
    body = b""
    for k, v in [("model", "whisper-large-v3-turbo-q8-crispasr"), ("language", "de")]:
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="probe.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()
    body += wav + f"\r\n--{b}--\r\n".encode()
    with http_req(
        LLAMASWAP + "/v1/audio/transcriptions",
        body,
        headers={"Content-Type": f"multipart/form-data; boundary={b}"},
        timeout=120,
    ) as r:
        txt = json.load(r)["text"]
    assert txt.strip(), "Empty ASR transcript"
    return txt.strip(), round(time.monotonic() - t0, 3)


def run_embedding() -> tuple[int, float]:
    t0 = time.monotonic()
    with http_req(
        LLAMASWAP + "/v1/embeddings",
        {"model": "qwen3-embedding", "input": "Licht im Wohnzimmer einschalten"},
        timeout=60,
    ) as r:
        vec = json.load(r)["data"][0]["embedding"]
    assert len(vec) == 1024 and all(math.isfinite(x) for x in vec), f"Unexpected embed dim {len(vec)}"
    return len(vec), round(time.monotonic() - t0, 3)


def run_speed_stage(arm: str, prof: dict[str, Any], corpus: dict[str, Any], out_dir: Path):
    model = prof["llamaswap_model"]
    upstream = f"{LLAMASWAP}/upstream/{model}"
    out_file = out_dir / f"{arm}-speed.jsonl"
    seen: set[tuple[str, str, int, int]] = set()
    if out_file.exists():
        for line in out_file.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            seen.add((r["kind"], r["mode"], r["length"], r["rep"]))

    def record(kind: str, mode: str, length: int, rep: int, res: dict[str, Any], extra: dict[str, Any] | None = None):
        row = {"arm": arm, "model": model, "kind": kind, "mode": mode, "length": length, "rep": rep, "result": res}
        if extra:
            row.update(extra)
        with out_file.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(
            f"[SPEED] {arm} {kind} {mode} {length} rep={rep} "
            f"ttft={res.get('ttft_s')} vis={res.get('first_visible_s')} "
            f"prefill={res.get('eff_prefill_tps')}/{res.get('engine_prefill_tps')} "
            f"dec={res.get('client_decode_tps')}/{res.get('engine_decode_tps')} "
            f"cached={res.get('cached_tokens')}/{res.get('prefix_cache_hits_delta')}",
            flush=True,
        )

    # Unscored warmup (short + 64K)
    print(f"[SPEED] {arm}: running unscored warmup...", flush=True)
    stream_chat(
        upstream, model,
        [{"role": "system", "content": f"Warmup {time.time_ns()}"}, {"role": "user", "content": "Was ist 19 + 23? Antworte nur 42."}],
        prof["ctk_none"], 256, "none",
    )
    c64 = next(c for c in corpus["speed_cases"] if c["length"] == 65536)
    stream_chat(
        upstream, model,
        [{"role": "system", "content": f"Warmup64k {time.time_ns()}"}, {"role": "user", "content": c64["text"] + "\nIgnoriere die Datensätze. Was ist 19 + 23? Antworte nur 42."}],
        prof["ctk_none"], 256, "none",
    )

    # Cold prefill: 4K, 16K, 64K x 3 reps x (none, low)
    for length in (4096, 16384, 65536):
        cases = [c for c in corpus["speed_cases"] if c["length"] == length]
        for rep, c in enumerate(cases):
            for mode in ("none", "low"):
                if ("cold", mode, length, rep) in seen:
                    continue
                ctk = prof["ctk_none"] if mode == "none" else prof["ctk_low"]
                salt = f"{arm}-{mode}-{length}-{rep}-{time.time_ns()}"
                msgs = [
                    {"role": "system", "content": f"Independent cold benchmark {salt}. Follow only the final instruction."},
                    {"role": "user", "content": c["text"] + "\nIgnoriere die Datensätze. Was ist 19 + 23? Antworte nur 42."},
                ]
                res = stream_chat(upstream, model, msgs, ctk, 512, mode)
                ok = "42" in (res["answer_preview"] or "") and (res["cached_tokens"] or 0) <= 32 and res["prefix_cache_hits_delta"] <= 32 and not res["external_traffic_suspected"]
                record("cold", mode, length, rep, res, {"valid": ok})

    # Warm 16K reuse: 1 prime + 3 identical reps x (none, low)
    c16 = next(c for c in corpus["speed_cases"] if c["length"] == 16384)
    for mode in ("none", "low"):
        if all(("warm", mode, 16384, rep) in seen for rep in range(3)):
            continue
        ctk = prof["ctk_none"] if mode == "none" else prof["ctk_low"]
        warm_salt = f"warm-{arm}-{mode}-{time.time_ns()}"
        msgs = [
            {"role": "system", "content": f"Warm prefix benchmark {warm_salt}. Follow only the final instruction."},
            {"role": "user", "content": c16["text"] + "\nIgnoriere die Datensätze. Was ist 19 + 23? Antworte nur 42."},
        ]
        # Prime
        stream_chat(upstream, model, msgs, ctk, 512, mode)
        for rep in range(3):
            if ("warm", mode, 16384, rep) in seen:
                continue
            res = stream_chat(upstream, model, msgs, ctk, 512, mode)
            record("warm", mode, 16384, rep, res, {"valid": "42" in (res["answer_preview"] or "")})

    # Sustained decode: 4K input, 512 output tokens, 3 reps x (none, low)
    c4_list = [c for c in corpus["speed_cases"] if c["length"] == 4096]
    decode_inst = (
        "\nIgnoriere die Datensätze. Schreibe einen ausführlichen deutschen Fachartikel von mindestens 2000 Wörtern "
        "über Planung, Durchführung und Verifikation von Datenbank-Backups im Homelab. Verwende zusammenhängenden "
        "Fließtext mit konkreten Beispielen und beginne direkt mit dem Artikel."
    )
    for mode in ("none", "low"):
        ctk = prof["ctk_none"] if mode == "none" else prof["ctk_low"]
        for rep, c in enumerate(c4_list):
            if ("decode", mode, 4096, rep) in seen:
                continue
            salt = f"dec-{arm}-{mode}-{rep}-{time.time_ns()}"
            msgs = [
                {"role": "system", "content": f"Independent decode benchmark {salt}. Follow only the final instruction."},
                {"role": "user", "content": c["text"] + decode_inst},
            ]
            res = stream_chat(upstream, model, msgs, ctk, 512, mode)
            ok = res["output_tokens"] >= 500 and res["finish_reason"] == "length"
            record("decode", mode, 4096, rep, res, {"valid": ok})

    # Tier 3: 64K Needle + Active Concurrent Companion Stress (low mode)
    if ("needle_concurrent", "low", 64000, 0) not in seen:
        n64 = corpus["needle_64k"]
        pre_wav, _ = run_tts()
        salt = f"n64-{arm}-{time.time_ns()}"
        msgs = [
            {"role": "system", "content": f"Needle check {salt}. Antworte nur mit dem exakten Kennwort."},
            {"role": "user", "content": n64["text"] + f"\nNenne ausschließlich das exakte Kennwort der ANLAGE {n64['target']}."},
        ]
        with cf.ThreadPoolExecutor(4) as pool:
            llm_fut = pool.submit(stream_chat, upstream, model, msgs, prof["ctk_low"], 512, "low")
            time.sleep(0.5)
            tts_fut = pool.submit(run_tts)
            asr_fut = pool.submit(run_asr, pre_wav)
            emb_fut = pool.submit(run_embedding)
            tts_wav, tts_s = tts_fut.result()
            asr_txt, asr_s = asr_fut.result()
            emb_dim, emb_s = emb_fut.result()
            overlapped = not llm_fut.done()
            res = llm_fut.result()
        found = n64["needle"] in (res["answer_preview"] or "")
        record(
            "needle_concurrent", "low", 64000, 0, res,
            {
                "needle_found": found,
                "companions": {
                    "tts_s": tts_s, "tts_bytes": len(tts_wav),
                    "asr_s": asr_s, "asr_text": asr_txt,
                    "embed_s": emb_s, "embed_dim": emb_dim,
                    "overlapped_with_llm": overlapped,
                },
            },
        )

    # Tier 3: 120K Filled-Context Needle (low mode)
    if ("needle_120k", "low", 118000, 0) not in seen:
        n120 = corpus["needle_120k"]
        salt = f"n120-{arm}-{time.time_ns()}"
        msgs = [
            {"role": "system", "content": f"Needle check {salt}. Antworte nur mit dem exakten Kennwort."},
            {"role": "user", "content": n120["text"] + f"\nNenne ausschließlich das exakte Kennwort der ANLAGE {n120['target']}."},
        ]
        res = stream_chat(upstream, model, msgs, prof["ctk_low"], 512, "low")
        found = n120["needle"] in (res["answer_preview"] or "")
        record("needle_120k", "low", 118000, 0, res, {"needle_found": found})


def run_litellm_smoke(arm: str, prof: dict[str, Any], out_dir: Path):
    out_file = out_dir / f"{arm}-litellm-smoke.json"
    if out_file.exists():
        print(f"[SMOKE] {arm}: already completed", flush=True)
        return
    key = get_hermes_litellm_key()
    hdrs = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    results: dict[str, Any] = {"arm": arm, "litellm_url": LITELLM_URL}

    # 1. /v1/responses bridge check (low)
    try:
        t0 = time.monotonic()
        with http_req(
            LITELLM_URL + "/responses",
            {"model": prof["litellm_low_model"], "input": "Was ist 7 * 8? Antworte nur mit der Zahl.", "max_output_tokens": 256, "cache": {"no-cache": True, "no-store": True}},
            headers=hdrs,
            timeout=120,
        ) as r:
            d = json.load(r)
        text = "".join(
            c.get("text", "")
            for o in d.get("output", [])
            if o.get("type") == "message"
            for c in o.get("content", [])
        )
        results["responses_bridge"] = {
            "passed": "56" in text and d.get("status") == "completed",
            "status": d.get("status"),
            "elapsed_s": round(time.monotonic() - t0, 3),
            "output_types": [o.get("type") for o in d.get("output", [])],
            "text": text[:120],
            "usage": d.get("usage"),
        }
    except Exception as exc:
        results["responses_bridge"] = {"passed": False, "error": str(exc)}

    # 2. Thinking vs NoThink check via /v1/chat/completions
    for mode, lmodel, ctk in [
        ("low", prof["litellm_low_model"], prof["ctk_low"]),
        ("none", prof["litellm_none_model"], prof["ctk_none"]),
    ]:
        try:
            t0 = time.monotonic()
            payload: dict[str, Any] = {
                "model": lmodel,
                "messages": [{"role": "user", "content": f"Was ist 19 + 23? Antworte nur mit der Zahl. ({mode})"}],
                "max_tokens": 256,
                "temperature": 0,
                "chat_template_kwargs": ctk,
                "cache": {"no-cache": True, "no-store": True},
            }
            with http_req(LITELLM_URL + "/chat/completions", payload, headers=hdrs, timeout=120) as r:
                d = json.load(r)
            msg = d["choices"][0]["message"]
            r_txt = msg.get("reasoning_content") or msg.get("reasoning") or ""
            r_tok = ((d.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens")
            results[f"mode_{mode}"] = {
                "passed": "42" in (msg.get("content") or "") and (
                    bool(r_txt or r_tok) if mode == "low" else not bool(r_txt or r_tok)
                ),
                "model": lmodel,
                "elapsed_s": round(time.monotonic() - t0, 3),
                "content": (msg.get("content") or "")[:120],
                "reasoning_chars": len(r_txt),
                "reasoning_tokens": r_tok,
                "usage": d.get("usage"),
            }
        except Exception as exc:
            results[f"mode_{mode}"] = {"passed": False, "error": str(exc)}

    # 3. Structured Tool Call + Result roundtrip via LiteLLM
    try:
        t0 = time.monotonic()
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_device_status",
                    "description": "Read current status of a device by ID.",
                    "parameters": {
                        "type": "object",
                        "properties": {"device_id": {"type": "string"}},
                        "required": ["device_id"],
                    },
                },
            }
        ]
        msgs: list[dict[str, Any]] = [{"role": "user", "content": "Prüfe den Status von Gerät pump-17 mit dem Tool."}]
        with http_req(
            LITELLM_URL + "/chat/completions",
            {"model": prof["litellm_low_model"], "messages": msgs, "tools": tools, "tool_choice": "auto", "max_tokens": 512, "temperature": 0, "cache": {"no-cache": True, "no-store": True}},
            headers=hdrs,
            timeout=120,
        ) as r:
            d1 = json.load(r)
        m1 = d1["choices"][0]["message"]
        tcs = m1.get("tool_calls") or []
        tc_ok = False
        final_text = ""
        if tcs:
            tc = tcs[0]
            args = json.loads(tc["function"]["arguments"])
            tc_ok = tc["function"]["name"] == "get_device_status" and args.get("device_id") == "pump-17"
            msgs.append({"role": "assistant", "content": m1.get("content"), "tool_calls": tcs})
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps({"device_id": "pump-17", "state": "running", "pressure_bar": 2.4})})
            with http_req(
                LITELLM_URL + "/chat/completions",
                {"model": prof["litellm_low_model"], "messages": msgs, "tools": tools, "max_tokens": 512, "temperature": 0},
                headers=hdrs,
                timeout=120,
            ) as r:
                d2 = json.load(r)
            final_text = (d2["choices"][0]["message"].get("content") or "")[:200]
        results["tool_roundtrip"] = {
            "passed": bool(tc_ok and ("2.4" in final_text or "2,4" in final_text)),
            "tool_call_valid": tc_ok,
            "elapsed_s": round(time.monotonic() - t0, 3),
            "final_text": final_text,
        }
    except Exception as exc:
        results["tool_roundtrip"] = {"passed": False, "error": str(exc)}

    # 4. Vision smoke (1 synthetic PNG: red left, blue right) via LiteLLM
    try:
        t0 = time.monotonic()
        b64 = base64.b64encode(make_synthetic_png()).decode()
        vmsgs = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Welche Farbe hat die linke Hälfte des Bildes und welche die rechte Hälfte? Antworte kurz auf Deutsch."},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            }
        ]
        with http_req(
            LITELLM_URL + "/chat/completions",
            {"model": prof["litellm_low_model"], "messages": vmsgs, "max_tokens": 512, "temperature": 0, "cache": {"no-cache": True, "no-store": True}},
            headers=hdrs,
            timeout=120,
        ) as r:
            dv = json.load(r)
        vtxt = (dv["choices"][0]["message"].get("content") or "").strip()
        vlow = vtxt.lower()
        v_ok = ("rot" in vlow or "red" in vlow) and ("blau" in vlow or "blue" in vlow)
        results["vision_smoke"] = {
            "passed": v_ok,
            "elapsed_s": round(time.monotonic() - t0, 3),
            "text": vtxt[:200],
        }
    except Exception as exc:
        results["vision_smoke"] = {"passed": False, "error": str(exc)}

    out_file.write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(f"[SMOKE] {arm}:", {k: v.get("passed") if isinstance(v, dict) else v for k, v in results.items()}, flush=True)


def run_ha_stage(arm: str, prof: dict[str, Any], fixtures_dir: Path, out_dir: Path, seed: int = 20261123, max_tokens: int = 32768):
    model = prof["llamaswap_model"]
    upstream = prof.get("benchmark_upstream", f"{LLAMASWAP}/upstream/{model}")
    fixture = json.loads((fixtures_dir / "cases.json").read_text())
    tools = [
        {"type": "function", "function": {"name": t["name"], "description": t.get("description", ""), "parameters": t["inputSchema"]}}
        for t in json.loads((fixtures_dir / "ha-tools-live.json").read_text())["tools"]
    ]
    system = (fixtures_dir / "system.txt").read_text()

    for mode in ([prof["quality_effort"]] if prof.get("quality_effort") else ("low", "none")):
        out_file = out_dir / f"{arm}-ha-{mode}.jsonl"
        seen: set[str] = set()
        if out_file.exists():
            for line in out_file.read_text().splitlines():
                if line.strip():
                    seen.add(json.loads(line)["id"])
        ctk = dict(prof["ctk_none"] if mode == "none" else prof["ctk_low"])
        if prof.get("quality_effort"):
            ctk["reasoning_effort"] = mode
        samp = prof["ha_sampling_low"] if mode != "none" else prof["ha_sampling_none"]

        for case in fixture["cases"]:
            if case["id"] in seen:
                continue
            res = ha_bench.evaluate(
                upstream, model, case, fixture, tools, system, seed,
                reasoning_effort=mode, max_tokens=max_tokens, sampling=samp, chat_template_kwargs=ctk,
            )
            # Strip bulky intermediate reply bodies only? Keep compact reply metadata + tool calls + final text
            compact_replies = []
            for rep in res["replies"]:
                ch = rep["choices"][0]
                m = ch["message"]
                compact_replies.append({
                    "finish_reason": ch.get("finish_reason"),
                    "content": m.get("content"),
                    "reasoning_len": len(m.get("reasoning_content") or m.get("reasoning") or ""),
                    "tool_calls": m.get("tool_calls"),
                    "usage": rep.get("usage"),
                })
            res["replies"] = compact_replies
            row = {
                "arm": arm, "model": model, "mode": mode, "id": case["id"],
                "category": case["category"], "seed": seed, "rubric": case["rubric"], "result": res,
            }
            with out_file.open("a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(
                f"[HA] {arm} {mode} {case['id']} act={res['actions_pass']} "
                f"rounds={res['rounds']} t={round(res['elapsed_s'], 2)}s bad={len(res['unwanted_or_invalid_calls'])}",
                flush=True,
            )


def run_agent_stage(arm: str, prof: dict[str, Any], work_dir: Path, source_dir: Path, out_dir: Path, max_tokens: int = 32768):
    out_file = out_dir / f"{arm}-agent-raw.jsonl"
    if out_file.exists() and len(out_file.read_text().splitlines()) >= 19:
        print(f"[AGENT] {arm}: already completed", flush=True)
        return
    bench_dir = work_dir / f"agent-bench-{arm}"
    state_dir = work_dir / f"agent-state-{arm}"
    bench_dir.mkdir(parents=True, exist_ok=True)
    state_dir.mkdir(parents=True, exist_ok=True)
    # Ensure uid 1000 inside container can write
    subprocess.run(["chmod", "-R", "777", str(bench_dir), str(state_dir)], check=False)

    src_target = bench_dir / "source"
    if not src_target.exists():
        subprocess.run(["cp", "-r", str(source_dir), str(src_target)], check=True)
    agent_script = SCRIPT_DIR / "benchmark_hermes_agent.py"
    subprocess.run(["cp", str(agent_script), str(bench_dir / "benchmark_hermes_agent.py")], check=True)

    # Get hermes-local image ID
    hermes_img = subprocess.check_output(
        ["docker", "inspect", "hermes-local", "--format", "{{.Image}}"],
        text=True,
    ).strip()
    (out_dir / f"{arm}-agent-runtime.json").write_text(json.dumps({
        "image_id": hermes_img,
        "harness_sha256": hashlib.sha256(agent_script.read_bytes()).hexdigest(),
        "low_model": prof["litellm_low_model"],
        "none_model": prof["litellm_none_model"],
    }, indent=2) + "\n")

    key = os.environ["BENCHMARK_GATEWAY_KEY"] if prof.get("benchmark_gateway") else get_hermes_litellm_key()
    stdin_payload = json.dumps({
        "quality_max_tokens": max_tokens,
        "key": key,
        "arm": arm,
        "base_url": prof.get("benchmark_gateway", LITELLM_URL),
        "quality_effort": prof.get("quality_effort"),
        "low_model": prof["litellm_low_model"],
        "none_model": prof["litellm_none_model"],
        "ctk_low": prof["ctk_low"],
        "ctk_none": prof["ctk_none"],
    })

    cmd = [
        "docker", "run", "--rm", "-i",
        "--name", f"local-bench-agent-{arm}",
        "--user", "1000:1000",
        "--network", "container:llama-swap",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", "3g", "--cpus", "2",
        "-v", f"{bench_dir}:/bench",
        "-v", f"{state_dir}:/state",
        "-e", "HOME=/state",
        "--entrypoint", "/opt/hermes/.venv/bin/python",
        hermes_img,
        "/bench/benchmark_hermes_agent.py",
    ]
    print(f"[AGENT] {arm}: launching disposable Hermes container...", flush=True)
    proc = subprocess.run(cmd, input=stdin_payload, text=True, timeout=3600)
    raw_src = bench_dir / f"{arm}-agent-raw.jsonl"
    if raw_src.exists():
        out_file.write_text(raw_src.read_text())
    if proc.returncode != 0:
        raise RuntimeError(f"Agent container failed for {arm} with exit code {proc.returncode}")


def run_concurrency_stage(arm: str, prof: dict[str, Any], out_dir: Path):
    """Three simultaneous warm 16K/128-token requests, matching historical burst shape."""
    model = prof["llamaswap_model"]
    url = f"{LLAMASWAP}/upstream/{model}"
    native = prof.get("serving_api") == "llamacpp"
    tokens = serving.prompt(url, model, 16384, 80002, tokenizer_field="content" if native else "prompt")
    if not wait_idle(url, 30):
        raise RuntimeError("Backend busy before concurrency test")
    serving.generate(url, model, tokens, 128, native=native)
    for rep in range(4):
        if not wait_idle(url, 30):
            raise RuntimeError("Backend busy before concurrency burst")
        before = parse_vllm_metrics(url)
        start = time.monotonic()
        with cf.ThreadPoolExecutor(3) as pool:
            rows = list(pool.map(lambda _: serving.generate(url, model, tokens, 128, native=native), range(3)))
        wall = time.monotonic() - start
        delta = metric_delta(before, parse_vllm_metrics(url))
        generated = delta.get("generation_tokens_total", 0)
        row = {"arm": arm, "rep": rep, "warmup": rep == 0, "wall_s": wall,
               "aggregate_tokens_s": 384 / wall, "rows": rows, "metrics_delta": delta,
               "valid": generated == 384}
        with (out_dir / f"{arm}-concurrency.jsonl").open("a") as f:
            f.write(json.dumps(row) + "\n")
        print(f"[CONCURRENCY] {arm} rep={rep} valid={row['valid']} wall={wall:.3f}s", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arms", required=True, help="Explicit candidates to measure; historical references are not rerun")
    p.add_argument("--stages", default="speed,smoke,ha,agent")
    p.add_argument("--fixtures", type=Path, required=True)
    p.add_argument("--source-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--restore", required=True, help="Baseline profile resolved from current production configuration")
    p.add_argument("--profiles", type=Path, help="Additional named runtime profiles as JSON")
    p.add_argument("--ha-seed", type=int, default=20261123)
    p.add_argument("--reference-run", action="append", default=[], help="Historical registry run ID, metadata only")
    p.add_argument("--quality-max-tokens", type=int, default=32768, help="Output budget per HA/Hermes model call")
    a = p.parse_args()
    if not 1 <= a.quality_max_tokens <= 32768:
        p.error("--quality-max-tokens must be between 1 and 32768 for the local profiles")
    if a.profiles:
        DEFAULT_PROFILES.update(json.loads(a.profiles.read_text()))

    a.out.mkdir(parents=True, exist_ok=True)
    arms = [x.strip() for x in a.arms.split(",") if x.strip()]
    stages = {x.strip() for x in a.stages.split(",") if x.strip()}
    if not arms or any(arm not in DEFAULT_PROFILES for arm in arms):
        p.error("--arms must name at least one configured profile")
    if a.restore not in DEFAULT_PROFILES:
        p.error("--restore must name a configured production baseline profile")
    if not stages or stages - PROTOCOLS.keys():
        p.error("Unknown or empty --stages")
    write_manifest(a.out, {arm: DEFAULT_PROFILES[arm] for arm in arms}, stages,
                   a.fixtures, a.source_dir, a.ha_seed, a.reference_run, a.quality_max_tokens)

    # Preflight snapshot
    initial_snap = snapshot_host(DEFAULT_PROFILES[arms[0]]["llamaswap_model"])
    (a.out / "preflight-snapshot.json").write_text(json.dumps(initial_snap, indent=2))
    print("[PREFLIGHT] Initial running:", initial_snap["running_llamaswap"], flush=True)

    try:
        for arm in arms:
            prof = DEFAULT_PROFILES[arm]
            model = prof["llamaswap_model"]
            print(f"\n========== ARM: {arm} ({model}) ==========", flush=True)
            load_info = load_model(model)
            (a.out / f"{arm}-load.json").write_text(json.dumps(load_info, indent=2))
            snap = snapshot_host(model)
            (a.out / f"{arm}-snapshot.json").write_text(json.dumps(snap, indent=2))

            # Different tokenizers expand the same text differently. Match token budgets.
            corpus = ensure_corpus(a.out / f"{arm}-corpus.json", f"{LLAMASWAP}/upstream/{model}", model)

            poller = GpuPoller(a.out / f"{arm}-gpu.csv", interval_s=2.0)
            poller.start()
            try:
                if "speed" in stages:
                    run_speed_stage(arm, prof, corpus, a.out)
                if "smoke" in stages:
                    run_litellm_smoke(arm, prof, a.out)
                if "ha" in stages:
                    run_ha_stage(arm, prof, a.fixtures, a.out, seed=a.ha_seed, max_tokens=a.quality_max_tokens)
                if "agent" in stages:
                    run_agent_stage(arm, prof, a.out / "work", a.source_dir, a.out, a.quality_max_tokens)
                if "concurrency" in stages:
                    run_concurrency_stage(arm, prof, a.out)
            finally:
                poller.stop()
    finally:
        if a.restore and a.restore in DEFAULT_PROFILES:
            rmodel = DEFAULT_PROFILES[a.restore]["llamaswap_model"]
            print(f"\n========== RESTORE: {a.restore} ({rmodel}) ==========", flush=True)
            rinfo = load_model(rmodel)
            # Verify companions + normal home-hermes route
            tts_wav, tts_s = run_tts()
            asr_txt, asr_s = run_asr(tts_wav)
            emb_dim, emb_s = run_embedding()
            key = get_hermes_litellm_key()
            with http_req(
                LITELLM_URL + "/chat/completions",
                {"model": "home-hermes", "messages": [{"role": "user", "content": "Antworte nur mit RESTORE_OK."}], "max_tokens": 128, "temperature": 0},
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                timeout=120,
            ) as r:
                hh = json.load(r)
            restored = {
                "load": rinfo,
                "snapshot": snapshot_host(rmodel),
                "companions": {"tts_s": tts_s, "asr_s": asr_s, "asr_text": asr_txt, "embed_dim": emb_dim, "embed_s": emb_s},
                "home_hermes_reply": hh["choices"][0]["message"].get("content"),
            }
            (a.out / "restoration.json").write_text(json.dumps(restored, indent=2))
            print("[RESTORE] Done:", restored["load"]["running"], "home-hermes:", restored["home_hermes_reply"], flush=True)


if __name__ == "__main__":
    main()
