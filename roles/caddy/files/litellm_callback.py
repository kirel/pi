"""Install the same route as the full template, preserving all other live settings."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HOST = "litellm.kirelabs.org"
CALLBACK = "/ui/mcp/oauth/callback"


def live():
    return json.loads(subprocess.run(
        ["curl", "-fsS", "--max-time", "5", "http://localhost:2019/config/"],
        check=True, capture_output=True,
    ).stdout)


def caddy(action, data):
    # A single-file Docker bind can point at an earlier inode after an atomic
    # template replacement. Pass exactly the bytes validated on the host.
    return subprocess.run(
        ["docker", "exec", "-i", "caddy", "caddy", action,
         "--adapter", "caddyfile", "--config", "-"],
        input=data, capture_output=True, check=True, timeout=30,
    ).stdout


def verify_delta(without, enabled):
    stripped = copy.deepcopy(enabled)
    servers = stripped["apps"]["http"]["servers"].values()
    site, = [route for server in servers for route in server["routes"]
             if route.get("match") == [{"host": [HOST]}]]
    rules = site["handle"][0]["routes"]
    rule = rules.pop(0)
    rule.pop("group", None)
    if rule != {
        "match": [{"method": ["GET", "HEAD"], "path": [CALLBACK]}],
        "handle": [{"handler": "rewrite", "uri": CALLBACK + "/"}],
    } or stripped != without:
        raise ValueError("unexpected configuration delta")
    if CALLBACK in json.dumps(rules):
        raise ValueError("duplicate callback rule")


def write(path, data):
    with path.open("r+b") as stream:
        stream.write(data)
        stream.truncate()
        stream.flush()
        os.fsync(stream.fileno())


def main(path, enable, check, snippet):
    old = path.read_bytes()
    marker = ("\n" + HOST + " {\n").encode()
    if old.count(marker) != 1 or old.count(snippet) > 1:
        raise ValueError("unexpected site layout")
    plain = old.replace(marker + snippet, marker)
    updated = plain.replace(marker, marker + snippet)
    before = live()
    if json.loads(caddy("adapt", old)) != before:
        raise ValueError("live configuration drift")
    candidate = updated if enable else plain
    caddy("validate", candidate)
    baseline = json.loads(caddy("adapt", plain))
    enabled = json.loads(caddy("adapt", updated))
    verify_delta(baseline, enabled)
    if old == candidate:
        print("converged")
        return
    if check:
        print("changed (plan only)")
        return
    backup = Path(tempfile.mkdtemp(dir="/var/backups", prefix="litellm-callback-"))
    (backup / "Caddyfile").write_bytes(old)
    (backup / "Caddyfile").chmod(0o600)
    if old != path.read_bytes() or before != live():
        raise ValueError("concurrent change")
    try:
        write(path, candidate)
        caddy("reload", candidate)
        if live() != (enabled if enable else baseline) or path.read_bytes() != candidate:
            raise RuntimeError("reload verification failed")
    except Exception:
        write(path, old)
        caddy("reload", old)
        if live() != before:
            raise RuntimeError("rollback verification failed")
        raise
    print("changed", backup)


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]), sys.argv[2] == "enable", sys.argv[3] == "check",
             sys.stdin.buffer.read().rstrip() + b"\n")
    except Exception as exc:
        # Never surface Caddyfile contents or adapter diagnostics.
        print("Failed", type(exc).__name__)
        sys.exit(1)
