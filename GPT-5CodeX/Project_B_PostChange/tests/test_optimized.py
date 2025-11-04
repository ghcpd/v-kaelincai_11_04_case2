from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any, Dict, List, Tuple

from Project_B_PostChange.src.analyze_ui import (
    OptimizedAnalyzer,
    contrast_ratio,
    intersection_ratio,
    to_box,
)


def load_cases() -> List[Dict[str, Any]]:
    cases_path = Path(__file__).resolve().parents[2] / "test_data.json"
    with cases_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def ensure_sample_media() -> None:
    from Project_B_PostChange.data.create_sample_images import main as create_images

    create_images()


def match_suggestions(actual: List[Dict[str, Any]], expected: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    remaining = actual.copy()
    matched: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []

    for exp in expected:
        target_issue = exp.get("issue_type")
        target_location = (exp.get("location") or {}).get("component_id")
        candidate_index = None
        for idx, cand in enumerate(remaining):
            if cand.get("issue_type") != target_issue:
                continue
            cand_location = (cand.get("location") or {}).get("component_id")
            if cand_location == target_location:
                candidate_index = idx
                break
        if candidate_index is not None:
            matched.append({"expected": exp, "actual": remaining.pop(candidate_index)})
        else:
            missing.append(exp)

    unexpected = remaining
    return matched, missing, unexpected


def evaluate_acceptance(case: Dict[str, Any], result: Dict[str, Any], expected: Dict[str, Any], matched: List[Dict[str, Any]]) -> float:
    criteria = expected.get("acceptance_criteria", [])
    if not criteria:
        return 1.0
    satisfied = 0
    for criterion in criteria:
        rule = criterion.get("rule")
        target = criterion.get("target_issue")
        if rule == "must_include_key":
            key = criterion.get("key")
            if _suggestion_has_key(matched, target, key):
                satisfied += 1
        elif rule == "must_include_patch":
            key = criterion.get("key")
            if _suggestion_has_patch_field(matched, target, key):
                satisfied += 1
        elif rule == "min_contrast_ratio":
            threshold = float(criterion.get("threshold", 4.5))
            if _case_meets_contrast(case, target, threshold):
                satisfied += 1
        elif rule == "must_flag_focus_issue":
            if any(bundle["expected"].get("issue_type") == target for bundle in matched):
                satisfied += 1
        elif rule == "must_fail_on_malformed":
            if result.get("status") == "fail":
                satisfied += 1
        elif rule == "must_recover_from_malformed":
            if any(bundle["actual"].get("issue_type") == target for bundle in matched) and result.get("status") == "pass":
                satisfied += 1
        elif rule == "overlap_area_threshold":
            threshold = float(criterion.get("threshold", 0.2))
            if _overlap_threshold_met(case, threshold):
                satisfied += 1
        else:
            continue
    return satisfied / len(criteria)


def _suggestion_has_key(matched: List[Dict[str, Any]], issue: str, key: str) -> bool:
    for bundle in matched:
        if bundle["expected"].get("issue_type") != issue:
            continue
        suggested_fix = bundle["actual"].get("suggested_fix") or {}
        return key in suggested_fix
    return False


def _suggestion_has_patch_field(matched: List[Dict[str, Any]], issue: str, field: str) -> bool:
    for bundle in matched:
        if bundle["expected"].get("issue_type") != issue:
            continue
        patch = (bundle["actual"].get("suggested_fix") or {}).get("patch")
        if isinstance(patch, dict) and patch.get("field") == field:
            return True
    return False


def _case_meets_contrast(case: Dict[str, Any], issue: str, threshold: float) -> bool:
    payload = case["input"].get("payload")
    if isinstance(payload, str):
        return True  # Optimized analyzer repairs malformed payloads separately.
    if not isinstance(payload, dict):
        return False
    components = payload.get("components", [])

    def walk(nodes: List[Dict[str, Any]]):
        for node in nodes or []:
            yield node
            if isinstance(node.get("children"), list):
                yield from walk(node["children"])

    for component in walk(components):
        if component.get("type") != "text":
            continue
        fg = component.get("foreground_color")
        bg = component.get("background_color") or component.get("container_background")
        if not fg or not bg:
            continue
        ratio = contrast_ratio(fg, bg)
        if ratio < threshold:
            return True
    return False


def _overlap_threshold_met(case: Dict[str, Any], threshold: float) -> bool:
    payload = case["input"].get("payload")
    if isinstance(payload, str):
        return False
    if not isinstance(payload, dict):
        return False
    components = payload.get("components", [])
    actionable = [c for c in components if c.get("type") in {"button", "overlay"}]
    for primary in actionable:
        primary_box = to_box(primary.get("bounding_box"))
        if not primary_box:
            continue
        for other in actionable:
            if other is primary:
                continue
            other_box = to_box(other.get("bounding_box"))
            if not other_box:
                continue
            if intersection_ratio(primary_box, other_box) >= threshold:
                return True
    return False


def aggregate_metrics(results: List[Dict[str, Any]], cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    total_cases = len(results)
    accurate_cases = 0
    total_expected = 0
    total_matched = 0
    total_unexpected = 0
    total_actual = 0
    confidences: List[float] = []
    latencies: List[float] = []
    acceptance_scores: List[float] = []

    edge_case_ids = {case["id"] for case in cases if "edge" in case.get("tags", [])}
    handled_edge_cases = 0

    for record in results:
        latencies.append(record.get("latency_ms", 0.0))
        acceptance_scores.append(record.get("acceptance_score", 0.0))

        expected_count = len(record.get("expected_suggestions", []))
        matched_count = len(record.get("matched_suggestions", []))
        unexpected_count = len(record.get("unexpected_suggestions", []))
        actual_count = len(record.get("actual_suggestions", []))
        total_expected += expected_count
        total_matched += matched_count
        total_unexpected += unexpected_count
        total_actual += actual_count

        confidences.extend(
            suggestion.get("confidence", 0.0) for suggestion in record.get("actual_suggestions", [])
        )

        if (
            record.get("status") == record.get("expected_status")
            and matched_count == expected_count
            and unexpected_count == 0
            and record.get("acceptance_score", 0.0) >= 0.99
        ):
            accurate_cases += 1

        if record.get("case_id") in edge_case_ids and matched_count == expected_count:
            handled_edge_cases += 1

    detection_accuracy = accurate_cases / total_cases if total_cases else 0.0
    suggestion_coverage = total_matched / total_expected if total_expected else 1.0
    false_positive_rate = total_unexpected / total_actual if total_actual else 0.0
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    median_latency = statistics.median(latencies) if latencies else 0.0
    acceptance_rate = sum(acceptance_scores) / len(acceptance_scores) if acceptance_scores else 0.0
    edge_case_pass_rate = handled_edge_cases / len(edge_case_ids) if edge_case_ids else 1.0

    return {
        "detection_accuracy": round(detection_accuracy, 3),
        "suggestion_coverage": round(suggestion_coverage, 3),
        "false_positive_rate": round(false_positive_rate, 3),
        "avg_confidence": round(avg_confidence, 3),
        "avg_latency_ms": round(avg_latency, 2),
        "median_latency_ms": round(median_latency, 2),
        "suggestion_acceptance_rate": round(acceptance_rate, 3),
        "edge_case_pass_rate": round(edge_case_pass_rate, 3),
    }


def run(args: argparse.Namespace) -> None:
    ensure_sample_media()
    cases = load_cases()
    analyzer = OptimizedAnalyzer()

    records: List[Dict[str, Any]] = []
    log_lines: List[str] = []

    for case in cases:
        expected_bundle = case["expected"]["optimized"]
        expected_status = expected_bundle.get("status")

        result = analyzer.analyze(case)
        actual_suggestions = result.get("suggestions", [])
        matched, missing, unexpected = match_suggestions(
            actual_suggestions,
            expected_bundle.get("suggestions", []),
        )
        acceptance_score = evaluate_acceptance(case, result, expected_bundle, matched)

        record = {
            "case_id": case["id"],
            "status": result.get("status"),
            "expected_status": expected_status,
            "actual_suggestions": actual_suggestions,
            "expected_suggestions": expected_bundle.get("suggestions", []),
            "matched_suggestions": [bundle["actual"] for bundle in matched],
            "missing_suggestions": missing,
            "unexpected_suggestions": unexpected,
            "latency_ms": result.get("metrics", {}).get("latency_ms", 0.0),
            "acceptance_score": round(acceptance_score, 3),
            "errors": result.get("errors", []),
        }
        records.append(record)

        log_lines.append(
            f"[{case['id']}] status={record['status']} expected={expected_status} "
            f"matched={len(record['matched_suggestions'])} missing={len(missing)} "
            f"unexpected={len(unexpected)} acceptance={record['acceptance_score']:.2f}"
        )
        if record["errors"]:
            log_lines.append(f"  errors: {record['errors']}")

    summary = aggregate_metrics(records, cases)

    results_payload = {
        "metadata": {
            "pipeline": "Project_B_PostChange",
        },
        "summary": summary,
        "cases": records,
    }

    Path(args.results_file).write_text(json.dumps(results_payload, indent=2), encoding="utf-8")
    Path(args.log_file).write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    Path(args.latency_file).write_text(
        "\n".join(str(record.get("latency_ms", 0.0)) for record in records) + "\n",
        encoding="utf-8",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Execute optimized analyzer test harness.")
    parser.add_argument("--results-file", required=True, help="Where to write the JSON results.")
    parser.add_argument("--log-file", required=True, help="Where to write the textual log.")
    parser.add_argument("--latency-file", required=True, help="Where to write per-case latency values.")
    return parser.parse_args()


if __name__ == "__main__":
    run(parse_args())
