#!/usr/bin/env bash
# LoopSpot launcher — auto-setup virtualenv and launch
set -euo pipefail
cd "$(dirname "$0")"
VENV=".venv"
[ -d "$VENV" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q -r requirements.txt 2>/dev/null || true
exec "$VENV/bin/python3" main.py "$@"
