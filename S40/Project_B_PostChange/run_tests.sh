#!/usr/bin/env bash
set -euo pipefail
if [ ! -d .venv ]; then
  python -m venv .venv
fi
source .venv/bin/activate
pip install --upgrade pip >/dev/null
pip install -r requirements_optimized.txt >/dev/null
pytest tests/test_optimized.py -q
