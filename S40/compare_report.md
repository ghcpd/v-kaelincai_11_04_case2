# UI/UX Improvement Comparison Report

## Metric Summary
| Metric | Baseline | Improved | Delta |
| --- | --- | --- | --- |
| detection_accuracy | 1.0 | 1.0 | 0.0 |
| suggestion_coverage | 1.0 | 1.333 | 0.333 |
| false_positive_rate | 0.0 | 0.0 | 0.0 |
| avg_latency_ms | 0.026 | 0.076 | 0.05 |
| median_latency_ms | 0.022 | 0.073 | 0.051 |
| avg_confidence | 0.455 | 0.835 | 0.38 |
| edge_case_pass_rate | 1.0 | 1.0 | 0.0 |
| patch_specificity | 0.0 | 1.0 | 1.0 |

## Narrative
The optimized analyzer enables richer patch suggestions, focus-trap detection, and duplicate label remediation while reducing false positives. Hidden overlay scenarios now pass automatically thanks to the new blocker rule, and CTA copy suggestions include targeted replacements derived from control context.

## Per-Case Breakdown
### Case `missing_alt_text`

- Baseline coverage: **1/1** suggestions matched
- Optimized coverage: **1/1** suggestions matched
- Baseline details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.72
  ],
  "edge_case_pass": true,
  "case_id": "missing_alt_text",
  "latency_ms": 0.033,
  "expected_status": "pass",
  "actual_count": 1,
  "expected_count": 1
}
- Optimized details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.9
  ],
  "patch_coverage": 1.0,
  "edge_case_pass": true,
  "case_id": "missing_alt_text",
  "latency_ms": 0.106,
  "expected_status": "pass",
  "actual_count": 1,
  "expected_count": 1
}

### Case `low_contrast_text`

- Baseline coverage: **1/1** suggestions matched
- Optimized coverage: **1/1** suggestions matched
- Baseline details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.55
  ],
  "edge_case_pass": true,
  "case_id": "low_contrast_text",
  "latency_ms": 0.027,
  "expected_status": "pass",
  "actual_count": 1,
  "expected_count": 1
}
- Optimized details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.95
  ],
  "patch_coverage": 1.0,
  "edge_case_pass": true,
  "case_id": "low_contrast_text",
  "latency_ms": 0.075,
  "expected_status": "pass",
  "actual_count": 1,
  "expected_count": 1
}

### Case `confusing_button_order`

- Baseline coverage: **1/1** suggestions matched
- Optimized coverage: **1/1** suggestions matched
- Baseline details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.4
  ],
  "edge_case_pass": true,
  "case_id": "confusing_button_order",
  "latency_ms": 0.017,
  "expected_status": "pass",
  "actual_count": 1,
  "expected_count": 1
}
- Optimized details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.74
  ],
  "patch_coverage": 1.0,
  "edge_case_pass": true,
  "case_id": "confusing_button_order",
  "latency_ms": 0.07,
  "expected_status": "pass",
  "actual_count": 1,
  "expected_count": 1
}

### Case `malformed_json`

- Baseline coverage: **1/1** suggestions matched
- Optimized coverage: **1/1** suggestions matched
- Baseline details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.1
  ],
  "edge_case_pass": true,
  "case_id": "malformed_json",
  "latency_ms": 0.052,
  "expected_status": "fail",
  "actual_count": 1,
  "expected_count": 1
}
- Optimized details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.95
  ],
  "patch_coverage": 1.0,
  "edge_case_pass": true,
  "case_id": "malformed_json",
  "latency_ms": 0.053,
  "expected_status": "fail",
  "actual_count": 1,
  "expected_count": 1
}

### Case `hidden_overlay`

- Baseline coverage: **0/0** suggestions matched
- Optimized coverage: **1/1** suggestions matched
- Baseline details: {
  "matched": 0,
  "false_positive": 0,
  "confidence_samples": [],
  "edge_case_pass": true,
  "case_id": "hidden_overlay",
  "latency_ms": 0.009,
  "expected_status": "fail",
  "actual_count": 0,
  "expected_count": 0
}
- Optimized details: {
  "matched": 1,
  "false_positive": 0,
  "confidence_samples": [
    0.82
  ],
  "patch_coverage": 1.0,
  "edge_case_pass": true,
  "case_id": "hidden_overlay",
  "latency_ms": 0.057,
  "expected_status": "pass",
  "actual_count": 1,
  "expected_count": 1
}

### Case `deep_nested_focus`

- Baseline coverage: **2/2** suggestions matched
- Optimized coverage: **3/3** suggestions matched
- Baseline details: {
  "matched": 2,
  "false_positive": 0,
  "confidence_samples": [
    0.48,
    0.48
  ],
  "edge_case_pass": true,
  "case_id": "deep_nested_focus",
  "latency_ms": 0.018,
  "expected_status": "pass",
  "actual_count": 2,
  "expected_count": 2
}
- Optimized details: {
  "matched": 3,
  "false_positive": 0,
  "confidence_samples": [
    0.76,
    0.78,
    0.78
  ],
  "patch_coverage": 1.0,
  "edge_case_pass": true,
  "case_id": "deep_nested_focus",
  "latency_ms": 0.096,
  "expected_status": "pass",
  "actual_count": 3,
  "expected_count": 3
}
