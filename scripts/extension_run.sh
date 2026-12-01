#!/bin/sh
# Both PROTOCOL.md Methods commands in one heavy slot: cd toolkit && python3 -m prt heavy -- /bin/sh <pkg>/scripts/extension_run.sh run-1
set -u
PKG="$(cd "$(dirname "$0")/.." && pwd)"
RUN="${1:?run name}"
PY="$PKG/environment/.venv/bin/python"
echo "slot acquired $(date '+%Y-%m-%dT%H:%M:%S%z')"
"$PY" "$PKG/scripts/run_labels.py" --slice eval --run "$RUN"
rc=$?
echo "labels exit=$rc at $(date '+%Y-%m-%dT%H:%M:%S%z')"
[ "$rc" -eq 0 ] || exit "$rc"
"$PY" "$PKG/scripts/run_analysis.py" "$PKG/private/runs/extension/$RUN" "$PKG/results/extension/$RUN" \
  --chain qwen3_17b,granite33_2b,qwen25_15b,qwen25_05b
rc=$?
echo "analysis exit=$rc at $(date '+%Y-%m-%dT%H:%M:%S%z')"
exit "$rc"
