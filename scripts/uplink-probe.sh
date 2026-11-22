#!/usr/bin/env bash
# Bounded dual-stack connectivity probe. Small samples measure HTTPS completion,
# not line speed: TCP/TLS startup dominates 8 KiB. Rate is informational unless
# explicitly requesting >=256 KiB. Default payload budget: ~2.4 MB/day at 10 min.
# Exit: 0 ok, 1 degraded, 2 down, 3 push/config failure.
set -uo pipefail
export LC_ALL=C
BYTES="${UPLINK_PROBE_BYTES:-8192}"
MAX_TIME="${UPLINK_PROBE_MAX_TIME_SECONDS:-15}"
CONNECT_TIMEOUT="${UPLINK_PROBE_CONNECT_TIMEOUT_SECONDS:-6}"
MAX_LATENCY="${UPLINK_PROBE_MAX_LATENCY_SECONDS:-10}"
PING_COUNT="${UPLINK_PROBE_PING_COUNT:-5}"
PING_WAIT="${UPLINK_PROBE_PING_WAIT_SECONDS:-2}"
DEGRADED_KBPS="${UPLINK_PROBE_DEGRADED_KBPS:-512}"
LOSS_PCT="${UPLINK_PROBE_LOSS_PCT:-10}"
PUSH_CONFIG="${UPLINK_PROBE_PUSH_CONFIG:-}"
DOWNLOAD_HOST="${UPLINK_PROBE_DOWNLOAD_HOST:-speed.cloudflare.com}"

probe_ping() {
  local family="$1"; shift
  local target stats loss rtt
  for target in "$@"; do
    stats="$(ping "-${family}" -c "$PING_COUNT" -i 0.5 -W "$PING_WAIT" "$target" 2>/dev/null || true)"
    loss="$(printf '%s\n' "$stats" | sed -n 's/.*[, ] \([0-9.]\{1,\}\)% packet loss.*/\1/p')"
    rtt="$(printf '%s\n' "$stats" | sed -n 's|.*/\([0-9.]*\)/[0-9.]*/[0-9.]* ms.*|\1|p')"
    loss="${loss:-100}"; rtt="${rtt:--1}"
    # A 100%-loss summary is not a reply: try the alternate target.
    if awk -v l="$loss" 'BEGIN {exit !(l < 100)}'; then
      printf '%s %s\n' "$loss" "$rtt"
      return
    fi
  done
  printf '100 -1\n'
}

# Reject HTTP error pages, redirects, partial bodies and curl failures even when
# bytes were received. Limit download size and wall time on metered connections.
probe_download() {
  local family="$1" out rc=0 bytes elapsed code
  out="$(curl "-${family}" -fsS --connect-timeout "$CONNECT_TIMEOUT" \
    --max-time "$MAX_TIME" --max-filesize "$BYTES" -o /dev/null \
    -w '%{size_download} %{time_total} %{http_code}' \
    "https://${DOWNLOAD_HOST}/__down?bytes=${BYTES}" 2>/dev/null)" || rc=$?
  read -r bytes elapsed code <<< "${out:-0 0 000}"
  awk -v b="${bytes:-0}" -v t="${elapsed:-0}" -v c="${code:-000}" \
      -v rc="$rc" -v expected="$BYTES" 'BEGIN {
    valid = (rc == 0 && c == 200 && b == expected && t > 0)
    rate = (t > 0 ? b * 8 / t / 1000 : 0)
    printf "%d %.3f %.1f\n", valid, t, rate
  }'
}

read -r L4 R4 < <(probe_ping 4 8.8.8.8 1.1.1.1)
read -r L6 R6 < <(probe_ping 6 2606:4700:4700::1111 2620:119:35::1111)
read -r V4 T4 K4 < <(probe_download 4)
read -r V6 T6 K6 < <(probe_download 6)
STATE="$(awk -v l4="$L4" -v l6="$L6" -v v4="$V4" -v v6="$V6" \
  -v t4="$T4" -v t6="$T6" -v k4="$K4" -v k6="$K6" -v bytes="$BYTES" \
  -v latency="$MAX_LATENCY" -v rate="$DEGRADED_KBPS" -v loss="$LOSS_PCT" 'BEGIN {
    if (l4 >= 100 && l6 >= 100 && !v4 && !v6) {print "down"; exit}
    if (!v4 || !v6 || l4 > loss || l6 > loss || t4 > latency || t6 > latency ||
        (bytes >= 262144 && (k4 < rate || k6 < rate))) {print "degraded"; exit}
    print "ok"
  }')"
printf '{"ts":"%s","state":"%s","ipv4_loss_pct":%s,"ipv4_rtt_ms":%s,"ipv4_kbps":%s,"ipv6_loss_pct":%s,"ipv6_rtt_ms":%s,"ipv6_kbps":%s,"ipv4_https_ok":%s,"ipv6_https_ok":%s,"sample_bytes":%s}\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$STATE" "$L4" "$R4" "$K4" "$L6" "$R6" "$K6" "$V4" "$V6" "$BYTES"
printf 'uplink %s: IPv4 %s%% loss, IPv6 %s%% loss; HTTPS %ss/%ss (sample rate is not line speed)\n' "$STATE" "$L4" "$L6" "$T4" "$T6"

if [ -n "$PUSH_CONFIG" ]; then
  [ -r "$PUSH_CONFIG" ] || { echo 'push config unreadable' >&2; exit 3; }
  status=down; [ "$STATE" != ok ] || status=up
  message="$STATE: v4 loss=$L4% HTTPS=$V4 ${T4}s ${K4}kbps; v6 loss=$L6% HTTPS=$V6 ${T6}s ${K6}kbps"
  if [ "$STATE" = degraded ]; then
    message="$message; reachable but impaired"
  elif [ "$STATE" = down ]; then
    message="$message; no ping or successful HTTPS on either family"
  fi
  push_ping="$R4"; [ "$R4" != -1 ] || push_ping=0
  # Credential URL stays in a root-only curl config, never argv or tool output.
  response="$(curl --config "$PUSH_CONFIG" -fsS --max-time 10 --get \
    --data-urlencode "status=$status" --data-urlencode "msg=$message" \
    --data-urlencode "ping=$push_ping" 2>/dev/null)" || { echo 'Kuma push failed' >&2; exit 3; }
  if ! printf '%s' "$response" | python3 -c 'import json,sys; sys.exit(0 if json.load(sys.stdin).get("ok") is True else 1)' 2>/dev/null; then
    echo 'Kuma rejected heartbeat' >&2; exit 3
  fi
  echo 'Kuma push accepted'
fi
case "$STATE" in ok) exit 0;; degraded) exit 1;; *) exit 2;; esac
