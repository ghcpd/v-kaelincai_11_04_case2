#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv_original"

bash "$PROJECT_DIR/setup_original.sh"

source "$VENV_DIR/bin/activate"
python -m tests.test_original \
  --results-file "$PROJECT_DIR/results/results_original.json" \
  --log-file "$PROJECT_DIR/logs/log_original.txt" \
  --latency-file "$PROJECT_DIR/performance/time_original.txt"
deactivate
