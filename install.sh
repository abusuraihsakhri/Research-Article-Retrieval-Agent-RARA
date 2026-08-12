#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$ROOT"
PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || { echo "Python 3 is required."; exit 1; }
"$PYTHON" -m venv .venv
".venv/bin/python" -m pip install --upgrade pip
".venv/bin/python" -m pip install -r requirements.txt
".venv/bin/python" -m playwright install chromium || echo "Warning: browser download failed; configure Edge/Chrome in .env."
[ -f .env ] || cp .env.example .env
mkdir -p data/input data/papers data/logs data/browser_profile Output
echo "Installation complete. Run ./run.sh or double-click run.command."
