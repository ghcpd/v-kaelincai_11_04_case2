# Project Plan

## Overview
We will build two parallel UI/UX analysis pipelines:

- `Project_A_PreChange`: Baseline heuristic analyzer focusing on simple accessibility checks (missing alt text, low contrast, and button ordering).
- `Project_B_PostChange`: Enhanced analyzer adding OCR-backed text detection, color contrast using WCAG formulas, more robust JSON validation, and patch suggestion generation.

A shared master dataset and orchestration scripts will live at the repository root for reproducibility and comparison.

## Directory Layout
```
Project_A_PreChange/
  data/
  logs/
  performance/
  results/
  src/
  tests/
  requirements_original.txt
  run_tests.sh
  run_tests.ps1
  setup_original.sh

Project_B_PostChange/
  data/
  logs/
  performance/
  results/
  src/
  tests/
  requirements_optimized.txt
  run_tests.sh
  run_tests.ps1
  setup_optimized.sh

shared root files:
  README.md
  run_all.sh
  test_data.json
  generate_compare_report.py
  compare_report.md (generated)
  STRUCTURE_PLAN.md (this document)
```

## Data & Tests
- `test_data.json` at root will include at least five cases spanning normal, nested, malformed, hidden vulnerability, and complex duplicate-label scenarios.
- Each project will copy relevant fixtures into its `data/` folder for local execution (e.g., PNG placeholders, JSON samples).
- `tests/test_original.py` and `tests/test_optimized.py` will share a core evaluation helper but enforce different thresholds.

## Automation & Metrics
- Each project `run_tests.sh`/`.ps1` will provision a virtual environment, install dependencies, execute tests, and write structured metrics to `results/results_*.json`, `performance/time_*.txt`, and logs.
- `generate_compare_report.py` will combine both project metrics into `compare_report.md`, including summary tables and narrative.

## Key Features
- Baseline analyzer: simple rule-based parsing, color difference via naive luminance, tolerance to malformed inputs with error status.
- Improved analyzer: extended validation, color-contrast using WCAG, simulated OCR via placeholder (since offline), suggestion scoring, deduplication of issues, latency measurement.
- Both pipelines output structured suggestion objects: `{ "issue_type": ..., "severity": ..., "location": {...}, "suggested_fix": {...}, "confidence": float, "metadata": {...}}`.

## Next Steps
1. Implement baseline project according to above layout.
2. Implement improved project with advanced processing and metrics.
3. Populate shared dataset and master scripts, ensuring reproducibility and comparison outputs.
4. Execute automated tests and capture artifacts.
```
