# UI/UX Improvement Evaluation

## Overview
This workspace contains two projects used to evaluate AI model capabilities for UI/UX improvement tasks:
- Project_A_PreChange: Baseline heuristic pipeline.
- Project_B_PostChange: Improved pipeline with patch generation, ordering heuristics, and optional OCR.

## Scenario & Tasks
Models analyze UI JSON structures (and optionally images) to detect issues:
- missing_alt: Image lacks alt_text.
- low_contrast: Text/button color contrast ratio < 4.5.
- unclear_cta: Generic button label (e.g., "Click here").
- button_order: Destructive button appears before primary actions.
- malformed_child / malformed_input: Structural JSON issues.

Each suggestion includes: issue_type, severity, location, suggested_fix, confidence, and optional patch.

## Test Data
Root `test_data.json` defines 6 cases spanning normal, edge, malformed, and nested complexity. Each project duplicates this under `data/`.

## Running Tests
### Linux/macOS (bash)
```bash
bash Project_A_PreChange/run_tests.sh
bash Project_B_PostChange/run_tests.sh
bash run_all.sh
```
### Windows PowerShell
```powershell
powershell -ExecutionPolicy Bypass -File Project_A_PreChange/run_tests.ps1
powershell -ExecutionPolicy Bypass -File Project_B_PostChange/run_tests.ps1
powershell -ExecutionPolicy Bypass -File run_all.ps1
```
Generates:
- Baseline: `results/results_original.json`, logs, performance timings.
- Improved: `results/results_optimized.json`.
- Comparison: `compare_report.md`.

## Metrics
- detection_accuracy: Expected issues found / expected count.
- suggestion_coverage: Same as detection accuracy baseline.
- patch_rate (improved only): Fraction of mandatory issues with a patch.
- false_positive_rate: Non-expected suggestions / total suggestions.
- avg/median latency: ms per case.
- avg_confidence: Mean confidence across suggestions.

## Extension Guidance
Add new heuristics by extending `analyze_ui.py` functions (e.g., focus trapping, keyboard nav order). Introduce localization by mapping label improvements per language. For human-in-the-loop, add a review queue storing suggestions lacking high confidence (<0.7).

## Pitfalls & Failure Modes
- Contrast heuristic limited to hex color forms (#RGB/#RRGGBB).
- OCR optional; without Tesseract alt text suggestions rely on generic placeholder.
- Generic CTA detection may overflag short branded labels.
- Patch simulation does not apply changes; only proposes modifications.
- Deeply nested dynamic arrays beyond provided cases untested.

## Limitations
Synthetic data cannot fully replicate real UI semantics, user flows, or interactive focus patterns. Suggestions do not validate actual color contrast post-change. No real screenshot pixel analysis beyond placeholders.

## Adding More Cases
Update root `test_data.json` with new objects including: id, description, input.ui_json/image_path, expected array, acceptance criteria. Re-run scripts for automatic metric inclusion.

## One-Click Full Run
```bash
bash run_all.sh
```
Or on PowerShell:
```powershell
powershell -ExecutionPolicy Bypass -File run_all.ps1
```

## Report
`generate_compare_report.py` produces `compare_report.md` summarizing metric deltas and narrative improvements.

## Safety
No external network calls. OCR depends on local Tesseract; if absent, pipeline degrades gracefully.

## Next Steps
- Implement focus order analysis.
- Add WCAG AA/AAA contrast thresholds.
- Introduce semantic similarity scoring for suggestion phrasing.
- Containerize with Docker for CI reproducibility.
