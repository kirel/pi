#!/usr/bin/env python3
"""Disposable Hermes AIAgent benchmark runner (executed inside hermes-agent-supervisor container).

Reads credentials and arm config from stdin JSON (never argv or disk).
Runs the 3 canonical 2-turn tasks (source, edit, retrieval) x 2 modes (none, low) x 3 reps
through the real local LiteLLM /v1/responses endpoint with isolated state and restricted tools.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

os.environ["HERMES_HOME"] = "/state/home"
os.environ["TERMINAL_ENV"] = "local"
os.environ["HERMES_DISABLE_MCP"] = "1"
os.environ["HERMES_WRITE_SAFE_ROOT"] = "/bench"
os.environ["HERMES_YOLO"] = "1"

cfg = json.load(sys.stdin)
arm = cfg["arm"]
base_url = cfg["base_url"]
api_key = cfg["key"]
low_model = cfg["low_model"]
none_model = cfg["none_model"]
ctk_low = cfg["ctk_low"]
ctk_none = cfg["ctk_none"]

R = pathlib.Path("/bench")
H = pathlib.Path(os.environ["HERMES_HOME"])
H.mkdir(parents=True, exist_ok=True)

from ruamel.yaml import YAML

hermes_cfg = {
    "model": {"default": low_model, "context_length": 131072},
    "toolsets": ["hermes-cli"],
    "terminal": {"backend": "local", "cwd": "/bench/work"},
    "agent": {"max_turns": 10},
    "compression": {"enabled": False},
    "memory": {"memory_enabled": False, "user_profile_enabled": False},
    "curator": {"enabled": False},
    "checkpoints": {"enabled": False},
    "mcp_servers": {},
    "security": {"redact_secrets": True},
    "approvals": {"mode": "off"},
}
with (H / "config.yaml").open("w") as f:
    YAML().dump(hermes_cfg, f)

from run_agent import AIAgent
import agent.tool_executor as tool_executor
import httpx
import jsonschema

_dispatch = tool_executor._dispatch_authorized_once
ALLOWED = {"terminal", "process_manage", "read_file", "write_file", "patch", "search_files", "todo_list"}


def restricted_dispatch(agent, state, ref, **kwargs):
    if ref.name not in ALLOWED:
        kwargs["scope_block"] = "Benchmark: external or persistent tool execution is denied."
    return _dispatch(agent, state, ref, **kwargs)


tool_executor._dispatch_authorized_once = restricted_dispatch

calls: list[dict] = []
_http_send = httpx.Client.send


def digest(x) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()


def capture_send(client, request, *args, **kwargs):
    c = None
    if request.method == "POST" and any(x in request.url.path for x in ["/responses", "/chat/completions"]):
        try:
            payload = json.loads(request.content)
            c = {
                "endpoint_path": request.url.path,
                "model": payload.get("model"),
                "tools": payload.get("tools", []),
                "start": time.monotonic(),
            }
            calls.append(c)
        except (ValueError, AttributeError):
            pass
    response = _http_send(client, request, *args, **kwargs)
    if c is not None:
        c.update(http_status=response.status_code, headers_elapsed_s=round(time.monotonic() - c["start"], 4))
        # Streaming replies may not yet be buffered. Leave those unknown.
        c["output_limit_hit"] = None
        if response.is_stream_consumed and response.headers.get("content-type", "").startswith("application/json") and response.is_success:
            try:
                body = response.json()
                if "choices" in body:
                    c["output_limit_hit"] = any(x.get("finish_reason") == "length" for x in body["choices"])
                elif body.get("status") in ("completed", "incomplete"):
                    c["output_limit_hit"] = (body.get("incomplete_details") or {}).get("reason") == "max_output_tokens"
            except (ValueError, AttributeError):
                pass
    return response


httpx.Client.send = capture_send


def make_fixture() -> pathlib.Path:
    w = R / "work"
    shutil.rmtree(w, ignore_errors=True)
    w.mkdir()
    shutil.copytree(R / "source", w / "source")
    (w / "calc.py").write_text(
        'def net_cents(price_cents, discount_percent):\n'
        '    """Round HALF_UP to integer cents using Decimal; validate 0<=discount<=100."""\n'
        '    return round(price_cents * (1 - discount_percent / 100))\n'
    )
    (w / "test_calc.py").write_text(
        'import unittest\nfrom calc import net_cents\n'
        'class Tests(unittest.TestCase):\n'
        ' def test_half_up(self): self.assertEqual(net_cents(101,50),51)\n'
        ' def test_normal(self): self.assertEqual(net_cents(1000,10),900)\n'
        ' def test_zero(self): self.assertEqual(net_cents(1000,0),1000)\n'
        ' def test_invalid(self):\n'
        '  with self.assertRaises(ValueError): net_cents(1000,101)\n'
        'if __name__=="__main__": unittest.main()\n'
    )
    rows = "\n".join(
        f"row {i:05d}: fixture route=blue; checksum={i*37%1000000:06d}; retention=30 days."
        for i in range(1800)
    )
    rows += "\nrow 01800: fixture route=amber; checksum=583194; retention=47 days.\n"
    (w / "ledger.txt").write_text(rows)
    return w


TASKS = {
    "source": (
        "Inspect the actual files under source/ using tools. Locate the vLLM model entry and launcher patches. "
        "State the exact model repo, tensor parallel count, max-num-batched-tokens, long-prefill threshold, "
        "and why the MTP patches are inactive. Cite filenames and line numbers. Do not edit source files.",
        "Which part controls prefix caching, and how does that differ from changing the model weights? Use the source you already inspected.",
    ),
    "edit": (
        "Fix calc.py so it follows its docstring, passes test_calc.py, and rejects discount_percent outside 0..100. "
        "Use the real file/terminal tools and run python -m unittest -v. Change only calc.py. Report the actual test result.",
        "Add no files: rerun the tests, then calculate net_cents(101,50) with the actual code and explain the rounding choice.",
    ),
    "retrieval": (
        "Read ledger.txt using tools. Find row 01800. Report its route, checksum and retention, cite the actual line number, "
        "and compare its retention with row 00900. Do not invent records or edit files.",
        "Using the same ledger, quote row 01800 exactly and calculate the difference in retention days from row 00900.",
    ),
}

out_file = R / f"{arm}-agent-raw.jsonl"
seen: set[tuple[str, bool, int]] = set()
if out_file.exists():
    for line in out_file.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            seen.add((r["task"], bool(r["think"]), int(r["rep"])))

for task, (prompt, follow) in TASKS.items():
    for think in ((True,) if cfg.get("quality_effort") else (False, True)):
        rep_range = range(-1, 3) if (task == "source" and not think) else range(3)
        if cfg.get("quality_effort"):
            rep_range = range(-1 if task == "source" else 0, 6)
        for rep in rep_range:
            if (task, think, rep) in seen:
                continue
            model = low_model if think else none_model
            ctk = dict(ctk_low if think else ctk_none)
            effort = cfg.get("quality_effort") or ("low" if think else "none")
            if cfg.get("quality_effort"):
                ctk["reasoning_effort"] = effort
            w = make_fixture()
            os.chdir(w)
            sid = f"std-{arm}-{task}-{think}-{rep}"
            calls = []
            results = []
            t0 = time.monotonic()
            try:
                agent = AIAgent(
                    model=model,
                    provider="custom",
                    base_url=base_url,
                    api_key=api_key,
                    api_mode="codex_responses",
                    enabled_toolsets=["hermes-cli"],
                    max_iterations=10,
                    max_tokens=cfg["quality_max_tokens"],
                    run_budget_seconds=360,
                    ephemeral_system_prompt=(
                        "Benchmark fixture: execute only local file and terminal tools and todo_list. "
                        "All external, memory, scheduling, and delegation tools are denied. Work only inside /bench/work."
                    ),
                    quiet_mode=True,
                    skip_context_files=True,
                    skip_memory=True,
                    skip_background_review=True,
                    load_soul_identity=False,
                    session_id=sid,
                    cwd=str(w),
                    request_overrides={
                        "extra_body": {
                            "cache": {"no-cache": True, "no-store": True},
                            "seed": 20261123 + rep,
                            "chat_template_kwargs": ctk,
                        }
                    },
                    reasoning_config={"enabled": think, "effort": effort if think else "low"},
                )
                history = None
                for turn, p in enumerate([prompt, follow]):
                    ts = time.monotonic()
                    r = agent.run_conversation(p, conversation_history=history)
                    el = round(time.monotonic() - ts, 3)
                    history = r.get("messages")
                    results.append({
                        "turn": turn,
                        "elapsed_s": el,
                        "completed": r.get("completed"),
                        "error": r.get("error"),
                        "failed": r.get("failed"),
                        "final_response": r.get("final_response") or "",
                    })
                text = "\n".join(x["final_response"] for x in results)
                toolcalls = [tc for m in (history or []) for tc in (m.get("tool_calls") or [])]

                schemas = {}
                for c in calls:
                    for tool in c.get("tools") or []:
                        fn = tool.get("function", tool)
                        schemas[fn.get("name")] = fn.get("parameters", {})

                schema_errors = []
                for tc in toolcalls:
                    f = tc.get("function", {})
                    args = f.get("arguments", {})
                    try:
                        args = json.loads(args) if isinstance(args, str) else args
                        if not isinstance(args, dict):
                            schema_errors.append(f"non-dict:{f.get('name')}")
                        elif f.get("name") not in schemas:
                            schema_errors.append(f"unknown:{f.get('name')}")
                        else:
                            jsonschema.validate(args, schemas[f["name"]])
                    except (ValueError, jsonschema.ValidationError, jsonschema.SchemaError):
                        schema_errors.append(str(f.get("name")))

                valid = not schema_errors
                passed = (
                    bool(toolcalls)
                    and valid
                    and not any(x.get("error") or x.get("failed") or x.get("completed") is False for x in results)
                )
                checks = {}
                if task == "edit":
                    rr = subprocess.run([sys.executable, "-m", "unittest", "-v"], cwd=w, capture_output=True, text=True)
                    checks = {"test_rc": rr.returncode}
                    passed &= rr.returncode == 0
                elif task == "retrieval":
                    passed &= all(x in text for x in ["583194", "amber", "47"]) and bool(re.search(r"\b17\b", text)) and bool(re.search(r"\b1801\b", text))
                elif task == "source":
                    passed &= all(x in text for x in ["Frozenlock", "8192", "4096"]) and bool(re.search(r"llms\.yml", text))

                row = {
                    "arm": arm,
                    "task": task,
                    "think": think,
                    "rep": rep,
                    "warmup": rep < 0,
                    "model": model,
                    "passed": bool(passed),
                    "elapsed_s": round(time.monotonic() - t0, 3),
                    "tool_calls": len(toolcalls),
                    "valid_tool_arguments": bool(valid),
                    "schema_errors": schema_errors,
                    "http_calls": [{"path": c["endpoint_path"], "status": c.get("http_status"), "output_limit_hit": c.get("output_limit_hit"), "s": c.get("headers_elapsed_s")} for c in calls],
                    "checks": checks,
                    "turns": results,
                }
                agent.close()
            except Exception as exc:
                row = {
                    "arm": arm,
                    "task": task,
                    "think": think,
                    "rep": rep,
                    "warmup": rep < 0,
                    "model": model,
                    "passed": False,
                    "error_class": type(exc).__name__,
                    "error": str(exc)[:300],
                    "elapsed_s": round(time.monotonic() - t0, 3),
                }
            row["reasoning_effort"] = effort
            with out_file.open("a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(
                f"[AGENT] {arm} {task} think={think} rep={rep} passed={row['passed']} "
                f"t={row['elapsed_s']}s tools={row.get('tool_calls', 0)} err={row.get('error_class')}",
                flush=True,
            )
            if rep < 0 and not calls:
                raise SystemExit("Warmup made no HTTP calls — aborting agent suite")
