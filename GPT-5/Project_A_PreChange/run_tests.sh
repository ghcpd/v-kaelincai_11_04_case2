#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv || true
source .venv/bin/activate
pip install -r requirements_original.txt
python tests/test_original.py > logs/log_original_console.txt
