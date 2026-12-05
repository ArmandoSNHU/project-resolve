#!/usr/bin/env bash
set -euo pipefail
# Fixed targets and JSON/exit contract are shared with the PowerShell launcher.
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if command -v python >/dev/null 2>&1; then
  python_bin="$(command -v python)"
elif command -v python3 >/dev/null 2>&1; then
  python_bin="$(command -v python3)"
else
  printf '%s\n' '{"schema_version":1,"error":"python_unavailable"}'
  exit 127
fi
exec "$python_bin" -I "$script_dir/diagnostics.py" "$@"
