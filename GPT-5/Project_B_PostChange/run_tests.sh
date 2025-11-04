#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv || true
source .venv/bin/activate
pip install -r requirements_optimized.txt || true
python tests/test_optimized.py > logs/log_optimized_console.txt
