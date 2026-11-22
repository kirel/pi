#!/bin/bash
set -euo pipefail
umask 077
root=/home/nuc/config/n8n-dashserv-backup
mkdir -p "$root"
chmod 700 "$root"
stamp=$(date -u +%Y%m%dT%H%M%SZ)
archive="$root/$stamp.tar.gz"
ssh -i /root/.ssh/n8n_backup_dashserv -o IdentitiesOnly=yes -o BatchMode=yes \
  -o StrictHostKeyChecking=yes -o HostKeyAlias=n8n-backup-dashserv \
  -o ConnectTimeout=15 -o ServerAliveInterval=15 -o ServerAliveCountMax=4 \
  daniel@2a06:de00:401:90cd::1 > "$archive.partial"
gzip -t "$archive.partial"
mv "$archive.partial" "$archive"
sha256sum "$archive" > "$archive.sha256"
echo "n8n backup fetched and verified: $archive"
