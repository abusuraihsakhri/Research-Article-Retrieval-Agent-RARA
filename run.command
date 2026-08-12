#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$ROOT"
if [ ! -x ".venv/bin/python" ]; then
  echo "Python environment not found. Run: ./install.sh"
  exit 1
fi
exec ".venv/bin/python" -m app.gui
