#!/usr/bin/env bash
# Fixed project targets. No credentials, response bodies, redirects or proxy use.
set -euo pipefail
if (( $# > 1 )); then echo 'Usage: diagnose.sh [--dry-run|--check-tools|run]' >&2; exit 2; fi
mode="${1:---dry-run}"
case "$mode" in
  --dry-run)
    echo 'dry_run=true vantage=linux-tools:data targets=api:8000,postgres:5432,redis:6379 checks=dns,tcp,http no_changes=true'
    exit 0 ;;
  --check-tools|run) ;;
  *) echo 'Usage: diagnose.sh [--dry-run|--check-tools|run]' >&2; exit 2 ;;
esac
for tool in timeout getent nc curl date; do
  command -v "$tool" >/dev/null || { printf 'missing_tool=%s\n' "$tool" >&2; exit 2; }
done
if [[ "$mode" == --check-tools ]]; then echo 'capabilities=ready network_calls=0'; exit 0; fi
printf 'checked_at=%s vantage=linux-tools:data target=project-resolve\n' "$(date -u +%FT%TZ)"
checks=0 failures=0
record() {
  local status=PASS
  checks=$((checks + 1))
  if [[ "$3" != 0 ]]; then status=FAIL; failures=$((failures + 1)); fi
  printf 'check=%s target=%s status=%s\n' "$1" "$2" "$status"
}
for pair in api:8000 postgres:5432 redis:6379; do
  host="${pair%:*}" port="${pair#*:}"
  result=0
  timeout 5 getent ahostsv4 "$host" >/dev/null 2>&1 || result=$?
  record dns "$host" "$result"
  result=0
  timeout 5 nc -z -w 3 "$host" "$port" >/dev/null 2>&1 || result=$?
  record tcp "$pair" "$result"
done
result=0
code=$(curl --noproxy '*' --proto '=http' --silent --output /dev/null --write-out '%{http_code}' \
  --connect-timeout 3 --max-time 12 --max-redirs 0 http://api:8000/health/ready) || result=$?
[[ "$code" == 200 ]] || result=1
record http api:8000 "$result"
printf 'checks=%s failures=%s\n' "$checks" "$failures"
(( failures == 0 ))
