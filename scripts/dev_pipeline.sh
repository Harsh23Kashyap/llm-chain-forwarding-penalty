#!/bin/sh
# Pre-seal development work in one heavy job: fetch pinned inputs, freeze chat templates, label the development slice.
set -eu
PKG="$(cd "$(dirname "$0")/.." && pwd)"
PY="$PKG/environment/.venv/bin/python"
cd "$PKG"
if [ ! -f environment/inputs.lock.json ]; then "$PY" scripts/fetch_inputs.py --init; else "$PY" scripts/fetch_inputs.py; fi
[ -f environment/chat_templates.json ] || "$PY" scripts/render_templates.py
"$PY" scripts/run_labels.py --slice dev --run "${1:-dev-1}"
