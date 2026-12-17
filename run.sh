#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

PY=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && \
     "$candidate" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done

if [ -z "$PY" ]; then
  echo "[error] Python 3.10 or newer was not found."
  echo "Install it from https://www.python.org/downloads/ and retry."
  exit 1
fi

# A .venv copied from another computer may point at a missing interpreter.
if [ -d ".venv" ]; then
  if [ ! -x ".venv/bin/python" ] || ! .venv/bin/python -c "pass" >/dev/null 2>&1; then
    echo "[setup] The existing .venv does not work on this computer. Rebuilding..."
    rm -rf .venv
  fi
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "[setup] Creating virtual environment..."
  "$PY" -m venv .venv
fi

# Repair an interrupted first-run install without touching a healthy environment.
if ! .venv/bin/python -c "import pygame, cv2, numpy" >/dev/null 2>&1; then
  echo "[setup] Installing dependencies. The first run needs internet access..."
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

if [ "${1:-}" = "--doctor" ]; then
  exec .venv/bin/python tools/doctor.py
fi

exec .venv/bin/python src/main.py "$@"