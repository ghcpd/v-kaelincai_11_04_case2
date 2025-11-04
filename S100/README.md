# Evaluation of GPT-5-Codex, GPT-5, Claude Sonnet 4.5, S100, and S40 on UI/UX Improvement

## 📚 Overview
This repository compares a baseline rule-based UI/UX analyzer (Project_A_PreChange) with an improved heuristic + simulation pipeline (Project_B_PostChange). Both systems consume structured UI JSON and optional screenshots to produce actionable accessibility and usability suggestions.

## 📂 Project Layout
- `Project_A_PreChange/`: Baseline analyzer with lightweight heuristics.
- `Project_B_PostChange/`: Enhanced analyzer featuring contrast validation, simulated OCR alignment, and focus-order checks.
- `test_data.json`: Master list of five scenarios spanning normal, edge, malformed, hidden vulnerability, and complex nested layouts.
- `run_all.sh`: One-click orchestrator that runs both projects and builds the comparison report.
- `generate_compare_report.py`: Aggregates metrics and produces `compare_report.md`.

Each project contains:
- `data/`: JSON payloads and sample PNG screenshots.
- `src/analyze_ui.py`: Analyzer implementation.
- `tests/`: Automated evaluators that ingest `test_data.json` and compute metrics.
- `requirements_*.txt`, `setup_*.sh`, `run_tests.sh`, `run_tests.ps1`: Reproducible environment tooling.
- `logs/`, `results/`, `performance/`: Generated artifacts after executing tests.

## 🚀 Quick Start
1. Ensure Python 3.10+ is available (the workspace is configured for Python 3.14).
2. Run the full experiment:
   ```bash
   bash run_all.sh
   ```
   A PowerShell alternative is available per project via `run_tests.ps1`.
3. Inspect outputs:
   - `Project_A_PreChange/results/results_original.json`
   - `Project_B_PostChange/results/results_optimized.json`
   - `compare_report.md` (auto-generated)

## 🧪 Test Scenarios
| Case ID | Scenario | Key Issue | Expected Outcome |
| --- | --- | --- | --- |
| case1_missing_alt | Accessibility label absent | Accessible suggestion + patch | Analyzer flags missing alt text |
| case2_low_contrast | Low contrast headline | Color replacement guidance | Analyzer proposes WCAG-compliant color |
| case3_malformed | Truncated JSON | Graceful failure | Analyzer returns `invalid_input` issue |
| case4_hidden_overlay | Overlay blocking CTA | Reposition guidance | Analyzer signals overlay coverage |
| case5_nested_duplicates | Nested cards with duplicate CTAs | Deduplication + focus order fixes | Analyzer emits patch suggestions |

Each case in `test_data.json` includes acceptance criteria, expected structured suggestions for both baseline and optimized pipelines, and simulated screenshots.

## 📈 Metrics & Reporting
Both test harnesses compute:
- Detection accuracy
- Suggestion coverage
- False-positive rate
- Average/median latency (ms)
- Average confidence
- Edge-case pass rate (optimized)
- Suggestion acceptance rate (optimized)

`generate_compare_report.py` renders a Markdown report comparing both pipelines and summarizing per-case diffs.

## ⚠️ Limitations
- Screenshot analysis uses placeholder 1×1 PNGs and simulated OCR values; integrate real assets for production.
- Contrast checks assume sRGB color space and do not yet handle gradients.
- Suggested patches focus on JSON-based UIs; real DOM diffs may require framework-specific adapters.

## 🔁 Extensibility
- Add more cases to `test_data.json` (e.g., localization, RTL layouts).
- Expand analyzers to parse HTML/ARIA attributes or mobile layout specs.
- Introduce human-in-the-loop review by logging flagged cases for manual QA.

For further experimentation, iterate on `Project_B_PostChange/src/analyze_ui.py` and update expectation tables accordingly.
