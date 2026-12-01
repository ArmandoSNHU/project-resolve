#!/usr/bin/env bash
set -euo pipefail
port="${1:-8088}"
[[ "$port" =~ ^[0-9]+$ ]] && (( port >= 1 && port <= 65535 )) || { echo 'Invalid local port' >&2; exit 1; }
printf 'checked_at=%s vantage=host-loopback target=project-resolve\n' "$(date -u +%FT%TZ)"
curl --fail --silent --show-error --max-time 12 "http://127.0.0.1:$port/health/ready"
printf '\n'
