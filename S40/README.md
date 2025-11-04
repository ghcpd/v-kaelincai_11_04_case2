# Evaluation of GPT-5-Codex, GPT-5, Claude Sonnet 4.5, S100, and S40 on Feature & improvement for UI/UX improvement

## 📋 Overview
This repository hosts two Python reference implementations that evaluate AI-driven UI/UX improvement workflows:

- **Project_A_PreChange** – legacy heuristic rules with limited remediation hints.
- **Project_B_PostChange** – upgraded analyzer with richer guidance, duplicate-label detection, overlay analysis, and patch suggestions.

Both projects ingest JSON UI descriptors (and optional screenshots), emit structured suggestions, and generate automated QA metrics.

## 🧪 Test Scenarios
`test_data.json` defines six reusable cases covering:

1. **Missing alt text** – accessibility regression on hero imagery.
2. **Low contrast text** – WCAG failure with muted labels.
3. **Confusing button order** – misaligned call-to-action sequencing.
4. **Malformed JSON** – truncated payload resiliency check.
5. **Hidden overlay** – focus trap created by invisible blockers.
6. **Deep nested focus** – duplicate aria-labels and repeat CTAs across wizard steps.

Each case includes:
- Input payload (JSON descriptor or malformed string).
- Expected baseline vs. optimized suggestion envelopes.
- Acceptance criteria and pass/fail expectations.

## 📁 Project Layout
```
Project_A_PreChange/
  src/analyze_ui.py           # Baseline heuristics
  tests/test_original.py      # Pytest harness + metrics aggregator
  data/                       # Shared scenarios (inherits root file)
  run_tests.(sh|ps1)          # One-click executors

Project_B_PostChange/
  src/analyze_ui.py           # Improved analyzer with patch proposals
  tests/test_optimized.py
  data/
  run_tests.(sh|ps1)

expected_outputs/             # Reference suggestion snapshots
run_all.(sh|ps1)              # Master executors
generate_compare_report.py    # Builds compare_report.md summary
``` 

## ⚙️ Environment Setup
```bash
# Linux/macOS via bash
bash run_all.sh
```
```powershell
# Windows PowerShell 5.1+
./run_all.ps1
```
Scripts will:
1. Create isolated virtualenvs per project.
2. Install dependencies (`pytest`, `Pillow`, `rapidfuzz`).
3. Generate placeholder screenshots.
4. Execute tests, producing:
   - `results/results_*.json`
   - `logs/log_*.txt`
   - `performance/time_*.txt`
5. Build `compare_report.md` with side-by-side metrics.

## 📊 Metrics Reported
Each harness writes detection accuracy, suggestion coverage, false-positive rate, average/median latency, average confidence, edge-case coverage, and (optimized) patch specificity. The comparison script collates deltas across projects and embeds per-case diffs for auditability.

## ⚠️ Limitations & Extensions
- Screenshots are synthetic placeholders; integrate live captures by dropping PNGs into each `data/` directory.
- Heuristics use rule-based approximations; plugging in actual OCR or design-token analysis modules requires extending `analyze_ui.py` while keeping outputs JSON-compatible.
- Suggested text comparisons rely on idempotent matching; adapt `_find_best_match` heuristics if integrating semantic embeddings.
- For localization, duplicate test cases with translated labels and expand acceptance criteria accordingly.

## 🚀 Next Steps
- Add more UI frameworks by converting native trees to the expected JSON schema.
- Expand latency benchmarking with real image analysis.
- Integrate human-in-the-loop verification by pushing suggestions to review queues and logging acceptance decisions.

Refer to inline comments within each project for implementation details and extend with confidence.
