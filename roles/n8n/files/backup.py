#!/usr/bin/env python3
"""Full cold-copy n8n backup; credentials stay inside a root-only archive."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess

def backup(root=Path("/var/backups/n8n")):
    root.mkdir(mode=0o700, exist_ok=True)
    os.chmod(root, 0o700)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    work = root / stamp
    work.mkdir(mode=0o700)
    info = json.loads(subprocess.check_output(["docker", "inspect", "n8n"]))[0]
    assert info["State"]["Running"] and not info["State"]["Paused"]
    (work / "runtime.json").write_text(json.dumps(info))
    sources = {m["Destination"]: m["Source"] for m in info["Mounts"]}
    subprocess.run(["docker", "pause", "n8n"], check=True, stdout=subprocess.DEVNULL)
    try:
        for mount, name in [("/home/node/.n8n", "state"), ("/tmp/data", "tmp-data"),
                            ("/opt/custom-certificates", "ca")]:
            subprocess.run(["cp", "-a", sources[mount], str(work / name)], check=True)
    finally:
        subprocess.run(["docker", "unpause", "n8n"], check=True, stdout=subprocess.DEVNULL)
    # The copied WAL travels with its database; verify only the isolated copy.
    db = sqlite3.connect(str(work / "state/database.sqlite"))
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    db.close()
    archive = root / (stamp + ".tar.gz")
    subprocess.run(["tar", "--acls", "--xattrs", "-czf", str(archive) + ".partial",
                    "-C", str(work), "."], check=True)
    os.replace(str(archive) + ".partial", archive)
    os.chmod(archive, 0o600)
    digest = hashlib.sha256()
    with archive.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    (root / (archive.name + ".sha256")).write_text(digest.hexdigest() + "  " + archive.name + "\n")
    # Never rotate away earlier recovery points as part of this migration.
    print("n8n backup verified:", archive)


if __name__ == "__main__":
    backup()
