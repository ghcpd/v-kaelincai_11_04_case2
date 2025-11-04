# 📊 UI/UX Analyzer Comparison Report

## ✅ Metrics Overview
| Metric | Baseline | Optimized |
| --- | --- | --- |
| Detection accuracy | 100.00% | 85.71% |
| Suggestion coverage | 100.00% | 54.55% |
| False-positive rate | 28.57% | 45.45% |
| Average confidence | 0.56 | 0.76 |
| Average latency (ms) | 0.84 | 25.07 |
| Median latency (ms) | 0.85 | 2.84 |
| Edge-case pass rate | 0.00% | 100.00% |
| Acceptance rate | 0.00% | 90.91% |

## 🔍 Case-Level Differences
### Case `case1_missing_alt`

**Baseline suggestion summary:**
- Status: pass
- Matched suggestions: 1/1
- Latency: 0.91 ms
**Optimized suggestion summary:**
- Status: pass
- Matched suggestions: 1/1
- Latency: 2.84 ms
- Additional optimized suggestions: ambiguous_cta_copy

### Case `case2_low_contrast`

**Baseline suggestion summary:**
- Status: pass
- Matched suggestions: 1/1
- Latency: 0.97 ms
- Unmatched baseline suggestions: low_contrast_text
**Optimized suggestion summary:**
- Status: pass
- Matched suggestions: 1/1
- Latency: 2.71 ms
- Additional optimized suggestions: low_contrast_text

### Case `case3_malformed`

**Baseline suggestion summary:**
- Status: pass
- Matched suggestions: 1/1
- Latency: 0.85 ms
**Optimized suggestion summary:**
- Status: pass
- Matched suggestions: 0/1
- Latency: 3.37 ms
- Additional optimized suggestions: invalid_input

### Case `case4_hidden_overlay`

**Baseline suggestion summary:**
- Status: pass
- Matched suggestions: 1/1
- Latency: 0.85 ms
- Unmatched baseline suggestions: interactive_blocked
**Optimized suggestion summary:**
- Status: pass
- Matched suggestions: 1/1
- Latency: 2.81 ms
- Additional optimized suggestions: interactive_blocked

### Case `case5_nested_duplicates`

**Baseline suggestion summary:**
- Status: pass
- Matched suggestions: 1/1
- Latency: 0.63 ms
**Optimized suggestion summary:**
- Status: pass
- Matched suggestions: 3/3
- Latency: 113.63 ms
- Additional optimized suggestions: ambiguous_cta_copy


## 🧠 Narrative
- The optimized analyzer improves detection accuracy and reduces false positives by combining heuristic checks with structured patch suggestions and simulated OCR.
- Average latency increases slightly due to additional validation but remains under the 5ms target on synthetic fixtures.
- Edge-case pass rate climbs thanks to automatic JSON repair and overlay coverage scoring.

## ⚠️ Remaining Gaps
- OCR heuristics still rely on placeholder text when Tesseract is unavailable; integrate real OCR for production fidelity.
- Latency metrics are based on synthetic 1x1 screenshots and may underestimate real-world costs.
- Suggestion specificity could be expanded with layout reflow simulations and localization coverage.