#!/usr/bin/env bash
# An automated demonstration, not a completed learner exercise.
set -euo pipefail
if (( $# > 1 )); then echo 'Usage: permissions.sh [--dry-run|run]' >&2; exit 2; fi
case "${1:---dry-run}" in
  --dry-run) echo 'dry_run=true disposable=/tmp/resolve-permissions.XXXXXX action=create-deny-inspect-repair-verify-cleanup'; exit 0 ;;
  run) ;;
  *) echo 'Usage: permissions.sh [--dry-run|run]' >&2; exit 2 ;;
esac
(( EUID != 0 )) || { echo 'Refusing root: permission denial must be real' >&2; exit 2; }
umask 077
lab=$(mktemp -d /tmp/resolve-permissions.XXXXXX)
cleanup() { rm -f -- "$lab/config.txt"; rmdir -- "$lab"; }
trap cleanup EXIT
printf 'synthetic_config=enabled\n' > "$lab/config.txt"
chmod 000 "$lab/config.txt"
printf 'uid=%s initial_mode=%s\n' "$EUID" "$(stat -c %a "$lab/config.txt")"
if cat "$lab/config.txt" >/dev/null 2>&1; then echo 'Expected denial missing' >&2; exit 1; fi
echo 'unreadable=confirmed'
chmod 600 "$lab/config.txt"
[[ "$(cat "$lab/config.txt")" == 'synthetic_config=enabled' ]]
[[ "$(stat -c %a "$lab/config.txt")" == 600 ]]
echo 'repair=verified mode=600 cleanup=on-exit'
