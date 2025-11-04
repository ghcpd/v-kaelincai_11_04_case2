"""Optimized pipeline regression tests and metrics collection."""
from __future__ import annotations

import json
import os
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Project_B_PostChange.src.analyze_ui import analyze

ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = ROOT / "test_data.json"
LOG_PATH = ROOT / "Project_B_PostChange" / "logs" / "log_optimized.txt"
RESULTS_PATH = ROOT / "Project_B_PostChange" / "results" / "results_optimized.json"
PERF_PATH = ROOT / "Project_B_PostChange" / "performance" / "time_optimized.txt"


def _ensure_dataset() -> List[Dict[str, Any]]:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            "Shared dataset missing; generate test_data.json before running optimized tests."
        )
    with open(DATASET_PATH, "r", encoding="utf-8") as stream:
        payload = json.load(stream)
    return payload["cases"]


def _tokenize(text: str) -> set:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _fuzzy_match(actual: Dict[str, Any], expected: Dict[str, Any]) -> bool:
    if expected.get("issue_type") != actual.get("issue_type"):
        return False
    if expected.get("severity") and expected["severity"] != actual.get("severity"):
        return False
    expected_location = expected.get("location", {})
    actual_location = actual.get("location", {})
    for key, value in expected_location.items():
        if value is None:
            continue
        if isinstance(value, list):
            if not set(value).issubset(set(actual_location.get(key, []))):
                return False
        else:
            if actual_location.get(key) != value:
                return False
    expected_patch = expected.get("suggested_fix", {}).get("patch")
    actual_patch = actual.get("suggested_fix", {}).get("patch")
    if expected_patch:
        if not actual_patch:
            return False
        for k, v in expected_patch.items():
            if v is None:
                continue
            if actual_patch.get(k) != v:
                return False
    expected_desc = expected.get("description")
    if expected_desc:
        expected_tokens = _tokenize(expected_desc)
        actual_tokens = _tokenize(actual.get("description", ""))
        if not expected_tokens.issubset(actual_tokens):
            return False
    return True


def _resolve_payload(case: Dict[str, Any]) -> Dict[str, Any]:
    payload = case["input"].copy()
    if "path" in payload:
        payload["path"] = payload["path"]
    if case.get("screenshot"):
        payload["screenshot"] = case["screenshot"]
    return payload


def evaluate_cases() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    cases = _ensure_dataset()
    rows: List[Dict[str, Any]] = []
    total_expected = 0
    total_matched = 0
    total_actual = 0
    accepted_suggestions = 0
    confidences: List[float] = []
    latencies: List[float] = []
    false_positive = 0
    evaluated_cases = 0
    edge_case_passes = 0

    for case in cases:
        payload = _resolve_payload(case)
        expected_bundle = case["expected"].get("optimized", {})
        expected_suggestions = expected_bundle.get("suggestions", [])
        expected_status = expected_bundle.get("status", case.get("expected_status", "pass"))
        total_expected += len(expected_suggestions)

        start = time.perf_counter()
        result = analyze(payload)
        latency = result.get("latency_ms", (time.perf_counter() - start) * 1000)
        latencies.append(latency)

        actual_suggestions = result.get("suggestions", [])
        total_actual += len(actual_suggestions)

        matched_ids = []
        for expected in expected_suggestions:
            match = next((s for s in actual_suggestions if _fuzzy_match(s, expected)), None)
            if match:
                matched_ids.append(match)
                confidences.append(match.get("confidence", 0.0))
            else:
                matched_ids.append(None)
        matched_count = sum(1 for m in matched_ids if m)
        total_matched += matched_count

        # Simulated acceptance rate: accept suggestions with confidence >= threshold
        acceptance_threshold = expected_bundle.get("acceptance_threshold", 0.6)
        accepted = [s for s in actual_suggestions if s.get("confidence", 0) >= acceptance_threshold]
        accepted_suggestions += len(accepted)

        unmatched_actual = [s for s in actual_suggestions if not any(_fuzzy_match(s, exp) for exp in expected_suggestions)]
        false_positive += len(unmatched_actual)

        case_status = "pass"
        if expected_status == "fail":
            if result.get("status") != "fail":
                case_status = "fail"
        else:
            if matched_count < len(expected_suggestions):
                case_status = "fail"

        if case.get("category") == "edge" and case_status == "pass":
            edge_case_passes += 1

        evaluated_cases += 1

        rows.append(
            {
                "case_id": case["id"],
                "status": case_status,
                "latency_ms": latency,
                "matched": matched_count,
                "expected": len(expected_suggestions),
                "unmatched_actual": unmatched_actual,
                "accepted_suggestions": len(accepted),
                "notes": case.get("acceptance_criteria"),
            }
        )

    detection_accuracy = total_matched / max(1, total_expected)
    suggestion_coverage = total_matched / max(1, total_actual)
    false_positive_rate = false_positive / max(1, total_actual)
    average_confidence = statistics.mean(confidences) if confidences else 0.0
    acceptance_rate = accepted_suggestions / max(1, total_actual)
    average_latency = statistics.mean(latencies) if latencies else 0.0
    median_latency = statistics.median(latencies) if latencies else 0.0
    edge_case_rate = edge_case_passes / max(1, len([c for c in cases if c.get("category") == "edge"]))

    metrics = {
        "detection_accuracy": round(detection_accuracy, 4),
        "suggestion_coverage": round(suggestion_coverage, 4),
        "false_positive_rate": round(false_positive_rate, 4),
        "average_confidence": round(average_confidence, 3),
        "suggestion_acceptance_rate": round(acceptance_rate, 4),
        "average_latency_ms": round(average_latency, 2),
        "median_latency_ms": round(median_latency, 2),
        "edge_case_pass_rate": round(edge_case_rate, 4),
        "cases_evaluated": evaluated_cases,
    }

    return rows, metrics


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    rows, metrics = evaluate_cases()
    _ensure_parent(LOG_PATH)
    _ensure_parent(RESULTS_PATH)
    _ensure_parent(PERF_PATH)

    with open(LOG_PATH, "w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row) + "\n")

    with open(RESULTS_PATH, "w", encoding="utf-8") as stream:
        json.dump({"cases": rows, "metrics": metrics}, stream, indent=2)

    with open(PERF_PATH, "w", encoding="utf-8") as stream:
        stream.write(json.dumps(metrics) + "\n")

    failed = [row for row in rows if row["status"] != "pass"]
    if failed:
        raise SystemExit(f"Optimized tests failed for cases: {[row['case_id'] for row in failed]}")


if __name__ == "__main__":
    main()
