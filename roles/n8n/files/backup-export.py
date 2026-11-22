#!/usr/bin/env python3
"""Forced SSH command: export only the latest completed n8n backup."""
from pathlib import Path
import shutil
import sys

archives = sorted(p for p in Path("/var/backups/n8n").glob("*.tar.gz")
                  if Path(str(p) + ".sha256").is_file())
if not archives:
    raise SystemExit("No completed n8n backup")
with archives[-1].open("rb") as stream:
    shutil.copyfileobj(stream, sys.stdout.buffer)
