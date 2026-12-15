"""Install a validated Caddy candidate only if all unrelated HTTP routes survive."""

import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def error(kind, value, tb):
    if isinstance(value, subprocess.CalledProcessError):
        print("step", value.cmd[0], value.cmd[5:6], value.returncode)
    while tb.tb_next and tb.tb_next.tb_frame.f_code.co_filename == "<string>":
        tb = tb.tb_next
    print(kind.__name__, "line", tb.tb_lineno)


sys.excepthook = error
cfg = json.load(sys.stdin)
domain = cfg["domain"]
edge = cfg["edge"]
path = Path(cfg["path"])
container = "litellm-remote-caddy-1" if edge else "caddy"
docker = ["docker", "exec", "-i", container]


def run(cmd, data=None):
    return subprocess.run(
        cmd, input=data, capture_output=True, check=True, timeout=30
    ).stdout


def caddy(action, data):
    return run(
        docker + ["caddy", action, "--config", "-", "--adapter", "caddyfile"], data
    )


def adapt(data):
    return json.loads(caddy("adapt", data))["apps"]["http"]["servers"]


def live():
    return json.loads(
        run(
            (docker if edge else [])
            + [
                "curl",
                "--max-time",
                "5",
                "-fsS",
                "http://localhost:2019/config/apps/http/servers/",
            ]
        )
    )


def unrelated(servers):
    result = copy.deepcopy(servers)
    for server in result.values():
        logs = server.get("logs", {})
        if domain in logs.get("skip_hosts", []):
            logs["skip_hosts"].remove(domain)
            if not logs["skip_hosts"]:
                del logs["skip_hosts"]
        server["routes"] = [
            r for r in server["routes"] if r.get("match") != [{"host": [domain]}]
        ]
    return result


old = path.read_bytes()
before = live()
assert before == adapt(old), "Live Caddy configuration differs from disk"
rendered = cfg["rendered"]
if edge:
    candidate = rendered.encode()
else:
    site = re.compile(r"(?ms)^" + re.escape(domain) + r" \{.*?^\}")
    formatted = run(docker + ["caddy", "fmt", "-"], rendered.encode()).decode()
    (block,) = site.findall(formatted)
    assert block.count("reverse_proxy") == 1
    assert "import internal_only" in block
    if cfg["bootstrap"]:
        block = block.replace(
            "import internal_only",
            "@outside not remote_ip " + cfg["controller"] + "\n        abort @outside",
        )
    text = old.decode()
    assert len(site.findall(text)) <= 1
    if cfg["remove"]:
        block = ""
    candidate = (
        site.sub(lambda _: block, text)
        if site.search(text)
        else text
        if cfg["remove"]
        else text.rstrip() + "\n\n" + block + "\n"
    ).encode()
caddy("validate", candidate)
after = adapt(candidate)
assert unrelated(before) == unrelated(after), "Unrelated Caddy drift"
matched = [
    srv
    for srv in after.values()
    for r in srv["routes"]
    if r.get("match") == [{"host": [domain]}]
]
if cfg["remove"]:
    assert not matched
else:
    assert len(matched) == 1 and matched[0]["listen"] == [":8443" if edge else ":443"]
if edge:
    assert not matched or matched[0]["strict_sni_host"]
    assert (
        not matched
        or matched[0]["routes"][-1]["handle"][0]["routes"][0]["handle"][0]["abort"]
    )
if candidate == old:
    print("converged")
elif cfg["check"]:
    print("planned")
else:
    backup = Path(tempfile.mkdtemp(dir="/var/backups", prefix="openwish-caddy-"))
    (backup / "Caddyfile").write_bytes(old)
    (backup / "Caddyfile").chmod(0o600)

    def apply(data):
        with path.open("r+b") as f:
            f.write(data)
            f.truncate()
            f.flush()
            os.fsync(f.fileno())
        caddy("reload", data)

    assert path.read_bytes() == old and live() == before
    try:
        apply(candidate)
        assert live() == after
    except Exception:
        apply(old)
        raise
    print("changed", backup)
