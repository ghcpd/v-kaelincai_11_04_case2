from __future__ import annotations

import json
import os
import statistics
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import pytest

from src.analyze_ui import analyze_ui
from .utils import ensure_sample_images

BASE_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = BASE_DIR / "results"
LOG_DIR = BASE_DIR / "logs"
PERF_DIR = BASE_DIR / "performance"
DATA_DIR = BASE_DIR / "data"

for folder in (RESULTS_DIR, LOG_DIR, PERF_DIR):
    folder.mkdir(parents=True, exist_ok=True)

ensure_sample_images(DATA_DIR)


def _load_cases() -> List[Dict[str, Any]]:
    data_path = DATA_DIR / "test_data.json"
    with open(data_path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if "inherit" in payload:
        inherited = (data_path.parent / payload["inherit"]).resolve()
        with open(inherited, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    return payload["cases"]


CASES = _load_cases()


class MetricsCollector:
    def __init__(self) -> None:
        self.records: List[Dict[str, Any]] = []

    def add_record(
        self,
        case_id: str,
        expected: Dict[str, Any],
        actual_suggestions: List[Dict[str, Any]],
        latency_ms: float,
    ) -> None:
        expected_suggestions = expected.get("suggestions", [])
        evaluation = _evaluate_case(expected_suggestions, actual_suggestions)
        evaluation.update(
            {
                "case_id": case_id,
                "latency_ms": latency_ms,
                "expected_status": expected.get("status", "pass"),
                "actual_count": len(actual_suggestions),
                "expected_count": len(expected_suggestions),
            }
        )
        self.records.append(evaluation)

    def summary(self) -> Dict[str, Any]:
        total_expected = sum(record["expected_count"] for record in self.records)
        total_detected = sum(record["matched"] for record in self.records)
        false_positives = sum(record["false_positive"] for record in self.records)
        latencies = [record["latency_ms"] for record in self.records]
        confidences = [
            confidence
            for record in self.records
            for confidence in record.get("confidence_samples", [])
        ]
        return {
            "detection_accuracy": round(total_detected / max(total_expected, 1), 3),
            "suggestion_coverage": round(total_detected / len(self.records), 3),
            "false_positive_rate": round(false_positives / max(total_expected, 1), 3),
            "avg_latency_ms": round(statistics.fmean(latencies), 3) if latencies else 0.0,
            "median_latency_ms": round(statistics.median(latencies), 3) if latencies else 0.0,
            "avg_confidence": round(statistics.fmean(confidences), 3) if confidences else 0.0,
            "edge_case_pass_rate": round(
                sum(1 for r in self.records if r.get("edge_case_pass", False))
                / max(len(self.records), 1),
                3,
            ),
        }


COLLECTOR = MetricsCollector()


def _evaluate_case(
    expected: List[Dict[str, Any]],
    actual: List[Dict[str, Any]],
) -> Dict[str, Any]:
    matched = 0
    false_positive = 0
    confidence_samples: List[float] = []
    remaining_actual = actual.copy()

    for expectation in expected:
        match_idx, confidence = _find_best_match(expectation, remaining_actual)
        if match_idx is not None:
            matched += 1
            confidence_samples.append(confidence)
            remaining_actual.pop(match_idx)
        else:
            false_positive += 0

    # Anything left in remaining_actual is a false positive with respect to expectations
    false_positive += len(remaining_actual)

    return {
        "matched": matched,
        "false_positive": false_positive,
        "confidence_samples": confidence_samples,
        "edge_case_pass": matched >= len(expected),
    }


def _normalise_location(location: str) -> str:
    return location.replace("component:", "").lower()


def _find_best_match(
    expected: Dict[str, Any],
    candidates: List[Dict[str, Any]],
) -> Tuple[Optional[int], float]:
    expected_issue = expected.get("issue_type")
    expected_location = _normalise_location(expected.get("location", ""))
    best_idx: Optional[int] = None
    best_score = 0.0

    for idx, candidate in enumerate(candidates):
        candidate_issue = candidate.get("issue_type")
        candidate_location = _normalise_location(candidate.get("location", ""))
        if candidate_issue != expected_issue:
            continue
        if candidate_location != expected_location:
            continue
        score = candidate.get("confidence", 0.5)
        if score >= best_score:
            best_idx = idx
            best_score = score

    return best_idx, best_score


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_cases(case: Dict[str, Any]) -> None:
    expected = case["expected_baseline"]
    start = time.perf_counter()
    result = analyze_ui(case["input"], project_root=str(BASE_DIR))
    latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
    suggestions = result.get("suggestions", [])

    COLLECTOR.add_record(case["id"], expected, suggestions, latency_ms)

    expected_status = expected.get("status", "pass")
    if expected_status == "fail":
        assert len(suggestions) == len(expected.get("suggestions", []))
    else:
        assert len(suggestions) >= len(expected.get("suggestions", []))
        for expected_suggestion in expected.get("suggestions", []):
            idx, _ = _find_best_match(expected_suggestion, suggestions)
            assert idx is not None, f"Missing expected suggestion {expected_suggestion}"


@pytest.fixture(scope="session", autouse=True)
def write_artifacts(request):
    yield
    summary = COLLECTOR.summary()
    results_payload = {
        "project": "Project_A_PreChange",
        "cases": COLLECTOR.records,
        "summary": summary,
    }
    (RESULTS_DIR / "results_original.json").write_text(
        json.dumps(results_payload, indent=2),
        encoding="utf-8",
    )
    LOG_DIR.joinpath("log_original.txt").write_text(
        "Baseline analysis complete\n" + json.dumps(summary, indent=2),
        encoding="utf-8",
    )
    PERF_DIR.joinpath("time_original.txt").write_text(
        "\n".join(
            f"{record['case_id']},{record['latency_ms']}" for record in COLLECTOR.records
        ),
        encoding="utf-8",
    )
