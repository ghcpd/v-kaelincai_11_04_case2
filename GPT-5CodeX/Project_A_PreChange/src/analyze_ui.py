"""Baseline UI analyzer relying on deterministic heuristics."""
from __future__ import annotations

import math
from dataclasses import dataclass
from time import perf_counter
from typing import Any, Dict, Iterable, List, Optional


@dataclass
class Suggestion:
    issue_type: str
    severity: str
    location: Dict[str, Any]
    suggested_fix: Dict[str, Any]
    confidence: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "issue_type": self.issue_type,
            "severity": self.severity,
            "location": self.location,
            "suggested_fix": self.suggested_fix,
            "confidence": self.confidence,
        }


class BaselineAnalyzer:
    def analyze(self, case: Dict[str, Any]) -> Dict[str, Any]:
        start = perf_counter()
        suggestions: List[Suggestion] = []
        status = "pass"
        errors: List[str] = []

        try:
            payload = case["input"]["payload"]
            if not isinstance(payload, dict):
                raise ValueError("Baseline pipeline expected parsed JSON object.")

            components = list(self._walk_components(payload.get("components", [])))

            suggestions.extend(self._check_missing_alt(components))
            suggestions.extend(self._check_contrast(components))
            suggestions.extend(self._check_overlap(components))
        except Exception as exc:  # baseline fails closed on malformed input
            status = "fail"
            errors.append(str(exc))
            suggestions.clear()

        latency_ms = (perf_counter() - start) * 1000
        return {
            "status": status,
            "suggestions": [s.to_dict() for s in suggestions],
            "metrics": {
                "latency_ms": latency_ms,
                "suggestion_count": len(suggestions),
            },
            "errors": errors,
        }

    def _walk_components(self, components: Iterable[Dict[str, Any]]) -> Iterable[Dict[str, Any]]:
        for component in components or []:
            yield component
            children = component.get("children")
            if isinstance(children, list):
                yield from self._walk_components(children)

    def _check_missing_alt(self, components: Iterable[Dict[str, Any]]) -> List[Suggestion]:
        suggestions: List[Suggestion] = []
        for component in components:
            if component.get("type") != "image":
                continue
            alt_text = component.get("alt_text", "") or ""
            if alt_text.strip():
                continue
            suggestions.append(
                Suggestion(
                    issue_type="missing_alt_text",
                    severity="high",
                    location={"component_id": component.get("id")},
                    suggested_fix={
                        "summary": "Add descriptive alt text to the hero image",
                        "patch": None,
                    },
                    confidence=0.72,
                )
            )
        return suggestions

    def _check_contrast(self, components: Iterable[Dict[str, Any]]) -> List[Suggestion]:
        suggestions: List[Suggestion] = []
        for component in components:
            if component.get("type") != "text":
                continue
            fg = component.get("foreground_color")
            bg = component.get("background_color") or component.get("container_background")
            if not fg or not bg:
                continue
            ratio = contrast_ratio(fg, bg)
            if ratio < 4.5:
                suggestions.append(
                    Suggestion(
                        issue_type="low_contrast_text",
                        severity="medium",
                        location={"component_id": component.get("id")},
                        suggested_fix={
                            "summary": "Increase contrast between text and background",
                            "patch": None,
                        },
                        confidence=0.65,
                    )
                )
        return suggestions

    def _check_overlap(self, components: Iterable[Dict[str, Any]]) -> List[Suggestion]:
        actionable = [
            c for c in components if c.get("type") in {"button", "overlay"} and c.get("bounding_box")
        ]
        overlaps: List[Suggestion] = []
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
                overlap_ratio = intersection_ratio(primary_box, other_box)
                if overlap_ratio >= 0.25:
                    overlaps.append(
                        Suggestion(
                            issue_type="potential_overlap",
                            severity="low",
                            location={"component_id": primary.get("id")},
                            suggested_fix={
                                "summary": "Review layout to avoid overlaps",
                                "patch": None,
                            },
                            confidence=0.4,
                        )
                    )
                    break
        return overlaps


def to_box(bounds: Any) -> Optional[List[float]]:
    if isinstance(bounds, (list, tuple)) and len(bounds) == 4:
        return [float(v) for v in bounds]
    return None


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


def hex_to_rgb(color: str) -> List[int]:
    color = color.lstrip("#")
    if len(color) != 6:
        raise ValueError(f"Unsupported color format: {color}")
    return [int(color[i : i + 2], 16) for i in range(0, 6, 2)]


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
    a_area = (ax2 - ax1) * (ay2 - ay1)
    if a_area <= 0:
        return 0.0
    return round(inter_area / a_area, 2)
