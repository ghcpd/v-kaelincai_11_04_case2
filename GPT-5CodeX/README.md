# Evaluation of GPT-5-Codex, GPT-5, Claude Sonnet 4.5, S100, and S40 on Feature & Improvement for UI/UX Improvement

This workspace compares a baseline UI/UX inspection pipeline with an improved post-change pipeline across five structured scenarios. Both projects operate on the shared `test_data.json` file, which captures accessibility and usability defects alongside expected outputs for the baseline and optimized analyzers.

## Repository Layout

- `Project_A_PreChange/` – Baseline heuristics-only pipeline and tests.
- `Project_B_PostChange/` – Enhanced pipeline with richer analysis, patch suggestions, and resilience improvements.
- `test_data.json` – Master list of scenarios with expected structured suggestions for both pipelines.
- `run_all.sh` – Orchestrates setup, testing, and comparison.
- `generate_compare_report.py` – Builds `compare_report.md` from test outputs.
- `compare_report.md` – Generated side-by-side analytics (created after running `run_all.sh`).

## Scenarios Covered

1. **Missing alt text** – Ensures non-decorative images include accessible descriptions.
2. **Low contrast text** – Flags WCAG contrast violations in promotional banners.
3. **Keyboard focus trap** – Detects modal dialogs that trap keyboard users.
4. **Malformed payload recovery** – Validates graceful handling of truncated JSON.
5. **Hidden actionable element** – Surfaces overlays hiding primary calls-to-action.

### Why these cases matter
- Missing alt text prevents assistive tech from conveying contextual imagery; regression risk is high when assets rotate frequently.
- Low contrast remains the most common WCAG failure and impacts readability for low-vision users; automated ratios enforce objective thresholds.
- Focus traps lock keyboard and switch-control users, blocking critical flows such as billing updates; modal heuristics catch missing dismiss targets.
- Malformed payloads simulate upstream instability; recovery logic avoids pipeline crashes and keeps auditing actionable.
- Hidden overlays mimic dark-pattern risks where high z-index elements mask CTAs; bounding-box heuristics keep critical actions visible.

### Pitfalls and failure modes
- Textual suggestion quality is rule-based, so paraphrasing may miss nuanced tone adjustments; human review is recommended for copy changes.
- OCR is stubbed for determinism; integrating real OCR (e.g., Tesseract) requires additional native dependencies and calibration.
- Layout analysis assumes static pixel bounds; responsive breakpoints or dynamic content could bypass overlap checks without further instrumentation.
- Decorative images can trigger false positives on alt-text rules; tagging `role: "decorative"` suppresses those flags.
- Contrast checks assume sRGB values derived from design tokens; mixed color spaces or gradients may yield false negatives without raster analysis.

Each scenario defines acceptance criteria governing what constitutes a valid correction (e.g., add alt text, provide patch data, maintain contrast thresholds). Tests score pipelines on coverage, false positives, simulated acceptance rate, latency, and edge-case resilience.

## Getting Started

1. Run `bash run_all.sh` (or the per-project scripts) on a system with Python 3.10+ and basic build tooling.
2. The scripts will create virtual environments, install dependencies, generate lightweight sample imagery via Pillow, and execute automated tests.
3. Review `compare_report.md` for quantitative metrics and qualitative diffs between baseline and improved suggestions.

## Extending the Evaluation

- Add new scenarios to `test_data.json` (e.g., localization, multi-language labels, touch targets).
- Introduce additional UI frameworks by enriching the component schema and the analyzers.
- Incorporate human-in-the-loop validation by flagging cases that require design review.
- Swap out heuristics for ML-based detectors by modifying `src/analyze_ui.py` in each project and extending the shared test harness.

## Limitations

- Synthetic fixtures cannot replace comprehensive usability testing with end users.
- OCR signals are simulated for repeatability; integrating real OCR requires installing Tesseract or comparable tools.
- Color analysis assumes sRGB and does not account for device-specific calibration.
- Suggested copy improvements rely on heuristics; nuanced tone adjustments still need human review.

## Extending Tests

- Add new cases to `test_data.json` for additional UI frameworks, localization, or multi-modal inputs (e.g., voice prompts).
- Extend the analyzers with ML-backed classifiers by swapping the heuristics in `src/analyze_ui.py` and adding model fixtures to `data/`.
- Introduce human-in-the-loop verification by logging suggestions requiring manual approval and updating acceptance rules accordingly.

For deeper customization, consult the per-project README sections inside each `tests` module or inline documentation within the analyzers. All code paths avoid external network calls to guarantee offline reproducibility.
