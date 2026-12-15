"""Reconcile just the remote UI callback on a running, single-file-bound Caddy."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HOST = "litellm-remote.kirelabs.org"
CALLBACK = "/ui/mcp/oauth/callback"
MOUNT = "/etc/caddy/Caddyfile"


def run(*args, data=None):
    return subprocess.run(
        ["docker", "exec", "-i", "litellm-remote-caddy-1", *args],
        input=data, capture_output=True, check=True, timeout=30,
    ).stdout


def adapt(data):
    return json.loads(run("caddy", "adapt", "--adapter", "caddyfile", "--config", "-", data=data))


def verify_current(path, data, config):
    if path.read_bytes() != data or run("cat", MOUNT) != data:
        raise ValueError("mount drift")
    if json.loads(run("curl", "-fsS", "--max-time", "5", "http://localhost:2019/config/")) != config:
        raise ValueError("live drift")


def without_callback(config):
    result = copy.deepcopy(config)
    servers = result["apps"]["http"]["servers"].values()
    (rules,) = [route["handle"][0]["routes"] for server in servers
                if server["listen"] == [":443"] for route in server["routes"]
                if route.get("match") == [{"host": [HOST]}]]
    present = rules[0]["handle"][0]["handler"] == "rewrite"
    if present:
        rule = rules.pop(0)
        rule.pop("group", None)
        if rule != {
            "match": [{"method": ["GET", "HEAD"], "path": [CALLBACK]}],
            "handle": [{"handler": "rewrite", "uri": CALLBACK + "/"}],
        }:
            raise ValueError("unexpected rewrite")
    if CALLBACK in json.dumps(rules) or rules[0]["handle"][0].get("status_code") != 403:
        raise ValueError("unexpected private site")
    return result, present


def install(path, data, config):
    # Keep the inode of the read-only single-file bind mount intact.
    with path.open("r+b") as stream:
        stream.write(data)
        stream.truncate()
        stream.flush()
        os.fsync(stream.fileno())
    if run("cat", MOUNT) != data:
        raise ValueError("stale mount")
    run("caddy", "reload", "--config", MOUNT, "--adapter", "caddyfile")
    verify_current(path, data, config)


def main(path, check, enable, candidate):
    old = path.read_bytes()
    before = adapt(old)
    verify_current(path, old, before)
    run("caddy", "validate", "--config", "-", "--adapter", "caddyfile", data=candidate)
    after = adapt(candidate)
    baseline, had = without_callback(before)
    proposed, has = without_callback(after)
    if has != enable:
        raise ValueError("callback missing or still present")
    if baseline != proposed:
        raise ValueError("unrelated drift")
    if had == has:
        print("converged")
        return
    if check:
        print("changed (plan only)")
        return
    backup = Path(tempfile.mkdtemp(dir="/var/backups", prefix="remote-mcp-callback-"))
    (backup / "Caddyfile").write_bytes(old)
    (backup / "Caddyfile").chmod(0o600)
    verify_current(path, old, before)
    try:
        install(path, candidate, after)
    except Exception:
        install(path, old, before)
        raise
    print("changed", backup)


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]), sys.argv[2] == "check", sys.argv[3] == "enable", sys.stdin.buffer.read())
    except Exception as exc:
        print("Failed", type(exc).__name__)
        sys.exit(1)
