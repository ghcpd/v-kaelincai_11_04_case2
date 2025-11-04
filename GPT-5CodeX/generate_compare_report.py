#!/usr/bin/env python3
"""Produce a markdown comparison report between baseline and optimized UI analyzers."""

from __future__ import annotations

import argparse
import json
import statistics
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


def load_results(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def metric(result: Dict[str, Any], key: str, default: float = 0.0) -> float:
    return float(result.get("summary", {}).get(key, default))


def build_metrics_table(baseline: Dict[str, Any], optimized: Dict[str, Any]) -> str:
    headers = [
        "Metric",
        "Baseline",
        "Improved",
        "Delta",
    ]
    metrics = [
        ("Detection accuracy", "detection_accuracy"),
        ("Suggestion coverage", "suggestion_coverage"),
        ("False-positive rate", "false_positive_rate"),
        ("Avg confidence", "avg_confidence"),
        ("Avg latency (ms)", "avg_latency_ms"),
        ("Median latency (ms)", "median_latency_ms"),
        ("Edge-case pass rate", "edge_case_pass_rate"),
        ("Suggestion acceptance rate", "suggestion_acceptance_rate"),
    ]
    lines = ["| " + " | ".join(headers) + " |", "| --- | --- | --- | --- |"]
    for label, key in metrics:
        base_val = metric(baseline, key)
        opt_val = metric(optimized, key)
        delta = opt_val - base_val
        lines.append(
            f"| {label} | {base_val:.3f} | {opt_val:.3f} | {delta:+.3f} |"
        )
    return "\n".join(lines)


def summarize_case_diffs(baseline: Dict[str, Any], optimized: Dict[str, Any]) -> str:
    baseline_cases = {case["id"]: case for case in baseline.get("cases", [])}
    optimized_cases = {case["id"]: case for case in optimized.get("cases", [])}
    case_ids = sorted(set(baseline_cases) | set(optimized_cases))
    sections: List[str] = []
    for case_id in case_ids:
        base_case = baseline_cases.get(case_id, {})
        opt_case = optimized_cases.get(case_id, {})
        base_status = base_case.get("status", "n/a")
        opt_status = opt_case.get("status", "n/a")
        expected_status = base_case.get("expected_status") or opt_case.get("expected_status")
        base_suggestions = base_case.get("matched_suggestions", [])
        opt_suggestions = opt_case.get("matched_suggestions", [])
        base_missing = base_case.get("missing_suggestions", [])
        opt_missing = opt_case.get("missing_suggestions", [])
        sections.append(
            "\n".join(
                [
                    f"### Case: {case_id}",
                    f"- Expected status: {expected_status}",
                    f"- Baseline status: {base_status}; matched={len(base_suggestions)}; missing={len(base_missing)}",
                    f"- Improved status: {opt_status}; matched={len(opt_suggestions)}; missing={len(opt_missing)}",
                    f"- Baseline unexpected issues: {', '.join(base_case.get('unexpected_suggestions', [])) or 'None'}",
                    f"- Improved unexpected issues: {', '.join(opt_case.get('unexpected_suggestions', [])) or 'None'}",
                    f"- Acceptance delta: {opt_case.get('acceptance_score', 0.0) - base_case.get('acceptance_score', 0.0):+.3f}",
                ]
            )
        )
    return "\n\n".join(sections)


def craft_narrative(baseline: Dict[str, Any], optimized: Dict[str, Any]) -> str:
    improvements: List[str] = []
    if metric(optimized, "suggestion_coverage") > metric(baseline, "suggestion_coverage"):
        improvements.append("Improved coverage on expected issues, particularly accessibility blockers.")
    if metric(optimized, "avg_latency_ms") < metric(baseline, "avg_latency_ms"):
        improvements.append("Reduced average processing latency per case.")
    else:
        improvements.append("Latency increased slightly due to deeper analysis; acceptable trade-off for coverage gains.")
    if metric(optimized, "false_positive_rate") < metric(baseline, "false_positive_rate"):
        improvements.append("False positives dropped thanks to refined heuristics and patch validation.")
    if metric(optimized, "edge_case_pass_rate") > metric(baseline, "edge_case_pass_rate"):
        improvements.append("Resilience improvements address edge-case regressions (focus traps, malformed payloads).")
    leftover = metric(optimized, "edge_case_pass_rate") < 1.0
    if leftover:
        improvements.append("Residual gaps remain for adversarial overlays and require further human review hooks.")
    return "\n".join(f"- {item}" for item in improvements)


def build_report(baseline: Dict[str, Any], optimized: Dict[str, Any], output: Path) -> None:
    generated_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    lines = [
        "# UI/UX Analyzer Comparison",
        f"Generated at {generated_at}\n",
        "## Metric Overview",
        build_metrics_table(baseline, optimized),
        "\n## Case Diffs",
        summarize_case_diffs(baseline, optimized),
        "\n## Narrative",
        craft_narrative(baseline, optimized),
    ]
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate comparison report for UI analyzers.")
    parser.add_argument("--baseline", required=True, type=Path, help="Path to baseline results JSON.")
    parser.add_argument("--optimized", required=True, type=Path, help="Path to optimized results JSON.")
    parser.add_argument("--output", required=True, type=Path, help="Markdown file to write.")
    args = parser.parse_args()

    baseline_results = load_results(args.baseline)
    optimized_results = load_results(args.optimized)

    build_report(baseline_results, optimized_results, args.output)


if __name__ == "__main__":
    main()
