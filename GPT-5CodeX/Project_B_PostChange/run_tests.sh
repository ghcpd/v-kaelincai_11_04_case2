#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv_optimized"

bash "$PROJECT_DIR/setup_optimized.sh"

source "$VENV_DIR/bin/activate"
python -m tests.test_optimized \
  --results-file "$PROJECT_DIR/results/results_optimized.json" \
  --log-file "$PROJECT_DIR/logs/log_optimized.txt" \
  --latency-file "$PROJECT_DIR/performance/time_optimized.txt"
deactivate
