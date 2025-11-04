"""Baseline automated evaluation for Project_A_PreChange.

The script loads the shared test cases, executes the baseline analyzer, and
verifies that the produced suggestions satisfy the acceptance criteria. It also
captures quantitative metrics for later comparison with the optimized pipeline.
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Project_A_PreChange.src.analyze_ui import analyze

ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = ROOT / "test_data.json"
LOG_PATH = ROOT / "Project_A_PreChange" / "logs" / "log_original.txt"
RESULTS_PATH = ROOT / "Project_A_PreChange" / "results" / "results_original.json"
PERF_PATH = ROOT / "Project_A_PreChange" / "performance" / "time_original.txt"


def _token_set(text: str) -> set:
    return {token.lower() for token in text.split() if token.strip()}


def _fuzzy_match(actual: Dict[str, Any], expected: Dict[str, Any]) -> bool:
    """Return True when ``actual`` suggestion satisfies ``expected`` spec."""
    for key in ["issue_type", "severity"]:
        if expected.get(key) and actual.get(key) != expected.get(key):
            return False

    if "location" in expected:
        for loc_key, loc_val in expected["location"].items():
            if loc_val is None:
                continue
            if isinstance(loc_val, (list, tuple)):
                actual_val = actual.get("location", {}).get(loc_key, [])
                if not set(loc_val).issubset(set(actual_val)):
                    return False
            else:
                if actual.get("location", {}).get(loc_key) != loc_val:
                    return False

    expected_fix = expected.get("suggested_fix", {})
    actual_fix = actual.get("suggested_fix", {})
    for fix_key, fix_val in expected_fix.items():
        if isinstance(fix_val, dict):
            actual_nested = actual_fix.get(fix_key, {})
            for nested_key, nested_val in fix_val.items():
                if nested_val is None:
                    continue
                if actual_nested.get(nested_key) != nested_val:
                    return False
        else:
            if actual_fix.get(fix_key) != fix_val:
                return False

    expected_desc_tokens = _token_set(expected.get("description", ""))
    actual_desc_tokens = _token_set(actual.get("description", ""))
    if expected_desc_tokens and not expected_desc_tokens.issubset(actual_desc_tokens):
        return False

    return True


def _load_cases() -> List[Dict[str, Any]]:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Shared dataset not found at {DATASET_PATH}. Generate it before running tests."
        )
    with open(DATASET_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)["cases"]


def _resolve_payload(case: Dict[str, Any]) -> Dict[str, Any]:
    payload = case["input"].copy()
    path = payload.get("path")
    if path:
        payload["path"] = path
    return payload


def evaluate_cases() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    cases = _load_cases()
    evaluation_rows: List[Dict[str, Any]] = []
    total_expected = 0
    total_matched = 0
    total_actual = 0
    passed_cases = 0
    latencies: List[float] = []
    confidences: List[float] = []

    for case in cases:
        if case.get("skip_for_baseline"):
            continue
        payload = _resolve_payload(case)
        start = time.perf_counter()
        result = analyze(payload)
        latency = result.get("latency_ms", (time.perf_counter() - start) * 1000)
        latencies.append(latency)

        expected_bundle = case["expected"].get("baseline", {})
        expected_suggestions = expected_bundle.get("suggestions", [])
        expected_status = expected_bundle.get("status", case.get("expected_status", "pass"))
        total_expected += len(expected_suggestions)

        actual_suggestions = result.get("suggestions", [])
        total_actual += len(actual_suggestions)

        matched = 0
        unmatched_actual = []
        acceptance_notes = []

        for expected in expected_suggestions:
            match = next(
                (
                    suggestion
                    for suggestion in actual_suggestions
                    if _fuzzy_match(suggestion, expected)
                ),
                None,
            )
            if match:
                matched += 1
                confidences.append(match.get("confidence", 0.0))
            else:
                acceptance_notes.append(f"Missing suggestion for {expected.get('issue_type')}")

        for suggestion in actual_suggestions:
            if not any(_fuzzy_match(suggestion, expected) for expected in expected_suggestions):
                unmatched_actual.append(suggestion)

        case_passed = bool(matched == len(expected_suggestions))
        if expected_status == "fail":
            case_passed = result.get("status") == "fail"
        if case_passed:
            passed_cases += 1

        total_matched += matched

        evaluation_rows.append(
            {
                "case_id": case["id"],
                "expected_suggestions": len(expected_suggestions),
                "matched_suggestions": matched,
                "unmatched_actual": unmatched_actual,
                "status": "pass" if case_passed else "fail",
                "latency_ms": latency,
                "notes": acceptance_notes,
            }
        )

    detection_accuracy = passed_cases / max(1, len([c for c in cases if not c.get("skip_for_baseline")]))
    suggestion_coverage = total_matched / max(1, total_expected)
    false_positive_rate = (total_actual - total_matched) / max(1, total_actual)
    avg_confidence = statistics.mean(confidences) if confidences else 0.0
    avg_latency = statistics.mean(latencies) if latencies else 0.0
    median_latency = statistics.median(latencies) if latencies else 0.0

    metrics = {
        "detection_accuracy": round(detection_accuracy, 4),
        "suggestion_coverage": round(suggestion_coverage, 4),
        "false_positive_rate": round(false_positive_rate, 4),
        "average_confidence": round(avg_confidence, 3),
        "average_latency_ms": round(avg_latency, 2),
        "median_latency_ms": round(median_latency, 2),
        "cases_evaluated": len(evaluation_rows),
    }

    return evaluation_rows, metrics


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    rows, metrics = evaluate_cases()

    _ensure_parent(LOG_PATH)
    _ensure_parent(RESULTS_PATH)
    _ensure_parent(PERF_PATH)

    with open(LOG_PATH, "w", encoding="utf-8") as log_file:
        for row in rows:
            log_file.write(json.dumps(row) + "\n")

    with open(RESULTS_PATH, "w", encoding="utf-8") as results_file:
        json.dump({"cases": rows, "metrics": metrics}, results_file, indent=2)

    with open(PERF_PATH, "w", encoding="utf-8") as perf_file:
        perf_file.write(json.dumps(metrics) + "\n")

    failed = [row for row in rows if row["status"] != "pass"]
    if failed:
        raise SystemExit(f"Baseline tests failed for cases: {[row['case_id'] for row in failed]}")


if __name__ == "__main__":
    main()
