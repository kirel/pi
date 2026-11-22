#!/usr/bin/env bash
# Isolated native HA checks; no live HA services or speaker playback.
set -euo pipefail
cd "$(dirname "$0")"
opts=(-o BatchMode=yes -o StrictHostKeyChecking=yes -o UpdateHostKeys=no)
scp -q "${opts[@]}" config.json check_offline.py root@192.168.50.5:/tmp/
ssh "${opts[@]}" root@192.168.50.5 'docker cp /tmp/config.json homeassistant:/tmp/doorbell-config.json; docker cp /tmp/check_offline.py homeassistant:/tmp/doorbell-check.py; docker exec homeassistant python /tmp/doorbell-check.py /tmp/doorbell-config.json'
