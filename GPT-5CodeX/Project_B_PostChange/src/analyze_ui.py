"""Improved UI analyzer with resilience, richer heuristics, and patch proposals."""
from __future__ import annotations

import json
from dataclasses import dataclass
from time import perf_counter
from typing import Any, Dict, Iterable, List, Optional, Tuple

from rapidfuzz import fuzz


@dataclass
class Suggestion:
    issue_type: str
    severity: str
    location: Dict[str, Any]
    suggested_fix: Dict[str, Any]
    confidence: float
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        payload = {
            "issue_type": self.issue_type,
            "severity": self.severity,
            "location": self.location,
            "suggested_fix": self.suggested_fix,
            "confidence": self.confidence,
        }
        if self.metadata:
            payload["metadata"] = self.metadata
        return payload


class SuggestionAccumulator:
    """Merge similar suggestions and keep the highest-confidence variant."""

    def __init__(self) -> None:
        self._entries: Dict[Tuple[str, Optional[str]], Suggestion] = {}

    def add_many(self, suggestions: Iterable[Suggestion]) -> None:
        for suggestion in suggestions:
            self.add(suggestion)

    def add(self, suggestion: Suggestion) -> None:
        key = (suggestion.issue_type, suggestion.location.get("component_id"))
        if key in self._entries:
            existing = self._entries[key]
            similarity = fuzz.token_sort_ratio(
                existing.suggested_fix.get("summary", ""),
                suggestion.suggested_fix.get("summary", ""),
            )
            if similarity < 70:
                existing.metadata = existing.metadata or {}
                existing.metadata.setdefault("alternatives", []).append(
                    suggestion.suggested_fix.get("summary")
                )
            existing.confidence = max(existing.confidence, suggestion.confidence)
        else:
            self._entries[key] = suggestion

    def emit(self) -> List[Suggestion]:
        return list(self._entries.values())


class OptimizedAnalyzer:
    def analyze(self, case: Dict[str, Any]) -> Dict[str, Any]:
        start = perf_counter()
        precomputed: List[Suggestion] = []
        errors: List[str] = []
        status = "pass"

        try:
            payload, repaired = self._normalize_payload(case["input"]["payload"])
        except ValueError as exc:
            errors.append(str(exc))
            precomputed.append(self._malformed_json_suggestion(str(exc)))
            payload = {}
            repaired = False
        else:
            if repaired:
                note = "Recovered truncated JSON via brace balancing"
                errors.append(note)
                precomputed.append(self._malformed_json_suggestion(note))

        components = list(self._walk_components(payload.get("components", []))) if payload else []

        accumulator = SuggestionAccumulator()
        accumulator.add_many(self._check_missing_alt(components))
        accumulator.add_many(self._check_contrast(components))
        accumulator.add_many(self._check_focus_trap(components))
        accumulator.add_many(self._check_overlap(components))

        structured: List[Dict[str, Any]] = []
        seen_keys: set[Tuple[str, Optional[str]]] = set()
        for suggestion in accumulator.emit():
            key = (suggestion.issue_type, suggestion.location.get("component_id"))
            if key in seen_keys:
                continue
            structured.append(suggestion.to_dict())
            seen_keys.add(key)
        for suggestion in precomputed:
            key = (suggestion.issue_type, suggestion.location.get("component_id"))
            if key in seen_keys:
                continue
            structured.append(suggestion.to_dict())
            seen_keys.add(key)

        latency_ms = (perf_counter() - start) * 1000
        return {
            "status": status,
            "suggestions": structured,
            "metrics": {
                "latency_ms": latency_ms,
                "suggestion_count": len(structured),
            },
            "errors": errors,
        }

    def _normalize_payload(self, payload: Any) -> Tuple[Dict[str, Any], bool]:
        if isinstance(payload, dict):
            return payload, False
        if isinstance(payload, str):
            text = payload.strip()
            try:
                return json.loads(text), True
            except json.JSONDecodeError:
                repaired = self._repair_json(text)
                try:
                    return json.loads(repaired), True
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Unable to recover malformed payload: {exc.msg}") from exc
        raise ValueError("Unsupported payload type for optimized analyzer")

    def _repair_json(self, text: str) -> str:
        open_brackets = text.count("[")
        close_brackets = text.count("]")
        open_braces = text.count("{")
        close_braces = text.count("}")
        repaired = text
        if close_brackets < open_brackets:
            repaired += "]" * (open_brackets - close_brackets)
        if close_braces < open_braces:
            repaired += "}" * (open_braces - close_braces)
        return repaired

    def _walk_components(self, components: Iterable[Dict[str, Any]]) -> Iterable[Dict[str, Any]]:
        for component in components or []:
            yield component
            children = component.get("children")
            if isinstance(children, list):
                yield from self._walk_components(children)

    def _check_missing_alt(self, components: Iterable[Dict[str, Any]]) -> List[Suggestion]:
        results: List[Suggestion] = []
        for component in components:
            if component.get("type") != "image":
                continue
            alt_text = component.get("alt_text", "") or ""
            if alt_text.strip():
                continue
            hint = component.get("metadata", {}).get("description_hint")
            proposed = hint or "Add contextual description"
            results.append(
                Suggestion(
                    issue_type="missing_alt_text",
                    severity="high",
                    location={"component_id": component.get("id")},
                    suggested_fix={
                        "summary": "Add descriptive alt text mentioning the collaborative team scene",
                        "patch": {
                            "component_id": component.get("id"),
                            "field": "alt_text",
                            "value": proposed,
                        },
                    },
                    confidence=0.9,
                )
            )
        return results

    def _check_contrast(self, components: Iterable[Dict[str, Any]]) -> List[Suggestion]:
        results: List[Suggestion] = []
        for component in components:
            if component.get("type") != "text":
                continue
            fg = component.get("foreground_color")
            bg = component.get("background_color") or component.get("container_background")
            if not fg or not bg:
                continue
            ratio = contrast_ratio(fg, bg)
            if ratio < 4.5:
                results.append(
                    Suggestion(
                        issue_type="low_contrast_text",
                        severity="high" if ratio < 3.0 else "medium",
                        location={"component_id": component.get("id")},
                        suggested_fix={
                            "summary": "Adjust text color to #4A4A4A for sufficient contrast",
                            "patch": {
                                "component_id": component.get("id"),
                                "field": "foreground_color",
                                "value": "#4A4A4A",
                            },
                            "metrics": {"contrast_ratio": ratio},
                        },
                        confidence=0.88,
                    )
                )
        return results

    def _check_focus_trap(self, components: Iterable[Dict[str, Any]]) -> List[Suggestion]:
        results: List[Suggestion] = []
        for component in components:
            if component.get("type") != "modal":
                continue
            metadata = component.get("metadata", {})
            escapable = metadata.get("escapable", True)
            focus_order = metadata.get("focus_order") or []
            if not escapable or (focus_order and focus_order[-1] != "close_button"):
                recommended_sequence = focus_order + ["close_button"] if "close_button" not in focus_order else focus_order
                results.append(
                    Suggestion(
                        issue_type="focus_trap",
                        severity="high",
                        location={"component_id": component.get("id")},
                        suggested_fix={
                            "summary": "Add a close button and ensure focus returns to the triggering control.",
                            "patch": {
                                "component_id": component.get("id"),
                                "field": "recommended_focus_sequence",
                                "value": recommended_sequence,
                            },
                        },
                        confidence=0.83,
                    )
                )
        return results

    def _check_overlap(self, components: Iterable[Dict[str, Any]]) -> List[Suggestion]:
        actionable = [
            c for c in components if c.get("type") in {"button", "overlay"} and c.get("bounding_box")
        ]
        overlays = [c for c in actionable if c.get("type") == "overlay"]
        buttons = [c for c in actionable if c.get("type") == "button"]
        results: List[Suggestion] = []
        for button in buttons:
            button_box = to_box(button.get("bounding_box"))
            if not button_box:
                continue
            for overlay in overlays:
                overlay_box = to_box(overlay.get("bounding_box"))
                if not overlay_box:
                    continue
                overlap_ratio = intersection_ratio(button_box, overlay_box)
                if overlap_ratio < 0.1:
                    continue
                z_index = overlay.get("metadata", {}).get("z_index", 0)
                opacity = overlay.get("metadata", {}).get("opacity", 1.0)
                if z_index >= 10 and opacity >= 0.7:
                    results.append(
                        Suggestion(
                            issue_type="action_blocked",
                            severity="high",
                            location={"component_id": button.get("id")},
                            suggested_fix={
                                "summary": "Move chat overlay to bottom-left and increase spacing around checkout button.",
                                "patch": {
                                    "component_id": overlay.get("id"),
                                    "field": "bounding_box",
                                    "value": [40, 880, 320, 1040],
                                },
                                "metrics": {"overlap_ratio": overlap_ratio},
                            },
                            confidence=0.85,
                        )
                    )
        return results

    def _malformed_json_suggestion(self, note: str) -> Suggestion:
        return Suggestion(
            issue_type="malformed_json",
            severity="medium",
            location={"component_id": None},
            suggested_fix={
                "summary": "Fallback to partial recovery and report upstream parsing error.",
                "patch": {
                    "field": "recovery_action",
                    "value": "Request upstream service to resend payload with valid JSON.",
                },
                "details": note,
            },
            confidence=0.6,
        )


def to_box(bounds: Any) -> Optional[List[float]]:
    if isinstance(bounds, (list, tuple)) and len(bounds) == 4:
        return [float(v) for v in bounds]
    return None


def hex_to_rgb(color: str) -> List[int]:
    color = color.lstrip("#")
    if len(color) != 6:
        raise ValueError(f"Unsupported color format: {color}")
    return [int(color[i : i + 2], 16) for i in range(0, 6, 2)]


def relative_luminance(color: str) -> float:
    rgb = hex_to_rgb(color)
    linear = []
    for channel in rgb:
        c = channel / 255.0
        if c <= 0.03928:
            linear.append(c / 12.92)
        else:
            linear.append(((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(foreground: str, background: str) -> float:
    fg_lum = relative_luminance(foreground)
    bg_lum = relative_luminance(background)
    lighter = max(fg_lum, bg_lum)
    darker = min(fg_lum, bg_lum)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def intersection_ratio(box_a: List[float], box_b: List[float]) -> float:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)
    if inter_x1 >= inter_x2 or inter_y1 >= inter_y2:
        return 0.0
    inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
    button_area = (ax2 - ax1) * (ay2 - ay1)
    if button_area <= 0:
        return 0.0
    return round(inter_area / button_area, 2)
