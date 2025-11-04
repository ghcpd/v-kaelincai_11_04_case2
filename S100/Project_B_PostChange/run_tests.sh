#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv_optimized"

if [ ! -d "$VENV_DIR" ]; then
  bash "$PROJECT_DIR/setup_optimized.sh"
else
  # shellcheck disable=SC1091
  source "$VENV_DIR/bin/activate"
  python -m pip install --upgrade pip >/dev/null
  python -m pip install -r "$PROJECT_DIR/requirements_optimized.txt" >/dev/null
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
python "$PROJECT_DIR/tests/test_optimized.py"
