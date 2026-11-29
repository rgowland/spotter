#!/usr/bin/env bash
# Show WARNING/ERROR/CRITICAL log lines written since the last check (session-start routine,
# Developer's Guide §9.2). Reads LOG_DIR from the environment or .env, defaulting to "logs".
set -euo pipefail

cd "$(dirname "$0")/.."

log_dir="${LOG_DIR:-}"
if [[ -z "$log_dir" && -f .env ]]; then
  log_dir="$(grep -E '^LOG_DIR=' .env | tail -1 | cut -d= -f2- || true)"
fi
log_dir="${log_dir:-logs}"

marker="$log_dir/.last_log_check"

if [[ ! -d "$log_dir" ]]; then
  echo "No log directory at $log_dir yet; nothing to check."
  exit 0
fi

if [[ -f "$marker" ]]; then
  files=$(find "$log_dir" -maxdepth 1 -name 'spotter.log*' -newer "$marker" | sort)
  since="since $(date -r "$marker" '+%Y-%m-%d %H:%M')"
else
  files=$(find "$log_dir" -maxdepth 1 -name 'spotter.log*' | sort)
  since="(first check)"
fi

echo "Log check $since in $log_dir"
found=0
for f in $files; do
  if grep -nE ' (WARNING|ERROR|CRITICAL) ' "$f" | grep -v 'Spotter prototype: no encryption'; then
    found=1
  fi
done
[[ $found -eq 0 ]] && echo "No warnings or errors."

touch "$marker"
