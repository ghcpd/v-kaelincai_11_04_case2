#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

pushd "$ROOT_DIR" >/dev/null

bash Project_A_PreChange/run_tests.sh
bash Project_B_PostChange/run_tests.sh

python generate_compare_report.py \
  --baseline Project_A_PreChange/results/results_original.json \
  --optimized Project_B_PostChange/results/results_optimized.json \
  --output compare_report.md

popd >/dev/null

echo "All pipelines executed. Review compare_report.md for details."
