#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

pushd "$ROOT_DIR/Project_A_PreChange" >/dev/null
bash ./run_tests.sh
popd >/dev/null

pushd "$ROOT_DIR/Project_B_PostChange" >/dev/null
bash ./run_tests.sh
popd >/dev/null

python "$ROOT_DIR/generate_compare_report.py"

echo "Comparison report written to $ROOT_DIR/compare_report.md"
