"""Baseline UI/UX analyzer.

This module implements a lightweight heuristic analyser that inspects JSON-based
UI descriptions for common accessibility and usability issues. It deliberately
keeps the rule set small to simulate a pre-change pipeline.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

DEFAULT_SEVERITY = {
    "missing_alt_text": "high",
    "low_contrast_text": "medium",
    "generic_cta": "medium",
    "disordered_primary_button": "low",
    "malformed_input": "critical",
}


@dataclass
class Suggestion:
    issue_type: str
    severity: str
    location: str
    suggested_fix: str
    confidence: float
    notes: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        payload = {
            "issue_type": self.issue_type,
            "severity": self.severity,
            "location": self.location,
            "suggested_fix": self.suggested_fix,
            "confidence": round(self.confidence, 3),
        }
        if self.notes:
            payload["notes"] = self.notes
        return payload


def analyze_ui(ui_descriptor: Any, *, project_root: Optional[str] = None) -> Dict[str, Any]:
    """Analyze a UI descriptor and return structured suggestions.

    Parameters
    ----------
    ui_descriptor: dict | str
        A dictionary representing the UI component tree, or a path to a JSON
        file containing one.
    project_root: str | None
        Optional base path for relative file resolution.

    Returns
    -------
    dict
        {"suggestions": List[dict], "analysis_log": List[str], "latency_ms": float,
         "status": "pass" | "fail"}
    """
    start = time.perf_counter()
    analysis_log: List[str] = []

    try:
        tree = _load_descriptor(ui_descriptor, project_root=project_root)
        analysis_log.append("descriptor_loaded")
    except ValueError as exc:
        latency = _elapsed_ms(start)
        suggestion = Suggestion(
            issue_type="malformed_input",
            severity=DEFAULT_SEVERITY["malformed_input"],
            location="input",
            suggested_fix=f"Unable to parse UI descriptor: {exc}",
            confidence=0.1,
        )
        return {
            "suggestions": [suggestion.as_dict()],
            "analysis_log": analysis_log + ["malformed_descriptor"],
            "latency_ms": latency,
            "status": "fail",
        }

    suggestions: List[Suggestion] = []
    for component in _iter_components(tree):
        suggestions.extend(_evaluate_component(component, analysis_log))

    latency = _elapsed_ms(start)
    return {
        "suggestions": [suggestion.as_dict() for suggestion in suggestions],
        "analysis_log": analysis_log,
        "latency_ms": latency,
        "status": "pass" if suggestions else "pass",
    }


def _load_descriptor(ui_descriptor: Any, *, project_root: Optional[str]) -> Dict[str, Any]:
    if isinstance(ui_descriptor, dict):
        return ui_descriptor
    if isinstance(ui_descriptor, str):
        path = ui_descriptor
        if project_root and not path.startswith("/") and ":" not in path:
            path = project_root + "/" + path
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(str(exc)) from exc
    raise ValueError(f"Unsupported descriptor type: {type(ui_descriptor)!r}")


def _iter_components(root: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    stack = [root]
    while stack:
        node = stack.pop()
        yield node
        for child in node.get("children", []) or []:
            if isinstance(child, dict):
                stack.append(child)


def _evaluate_component(component: Dict[str, Any], analysis_log: List[str]) -> List[Suggestion]:
    component_id = component.get("id") or component.get("name") or "?"
    component_type = (component.get("type") or "").lower()
    suggestions: List[Suggestion] = []

    if component_type in {"image", "img", "icon"}:
        alt_text = component.get("alt_text") or component.get("aria_label")
        if not alt_text:
            suggestions.append(
                Suggestion(
                    issue_type="missing_alt_text",
                    severity=DEFAULT_SEVERITY["missing_alt_text"],
                    location=f"component:{component_id}",
                    suggested_fix="Add a meaningful alt_text describing the image.",
                    confidence=0.72,
                    notes="Baseline rule: image components require alt_text.",
                )
            )
            analysis_log.append(f"missing_alt:{component_id}")

    if component_type in {"text", "label", "button"}:
        fg = component.get("text_color")
        bg = component.get("background_color")
        if fg and bg:
            contrast = _approx_contrast_ratio(fg, bg)
            if contrast is not None and contrast < 3.0:
                suggestions.append(
                    Suggestion(
                        issue_type="low_contrast_text",
                        severity=DEFAULT_SEVERITY["low_contrast_text"],
                        location=f"component:{component_id}",
                        suggested_fix="Increase color contrast to meet WCAG AA (ratio ≥ 4.5).",
                        confidence=0.55,
                        notes=f"Current contrast ratio ≈ {contrast:.2f}.",
                    )
                )
                analysis_log.append(f"low_contrast:{component_id}")

        label = (component.get("label") or component.get("text") or "").strip().lower()
        if label in {"click here", "submit", "go", "ok", "next"}:
            suggestions.append(
                Suggestion(
                    issue_type="generic_cta",
                    severity=DEFAULT_SEVERITY["generic_cta"],
                    location=f"component:{component_id}",
                    suggested_fix="Replace CTA with descriptive action (e.g. `Book appointment`).",
                    confidence=0.48,
                )
            )
            analysis_log.append(f"generic_cta:{component_id}")

    if component_type in {"layout", "container", "form"}:
        children = component.get("children") or []
        button_ids = [child.get("id") for child in children if isinstance(child, dict) and (child.get("type") or "").lower() == "button"]
        if len(button_ids) >= 2:
            priorities = [child.get("priority", "secondary") for child in children if isinstance(child, dict)]
            # naive detection: assume first primary button should appear before others
            primary_indices = [idx for idx, child in enumerate(children) if isinstance(child, dict) and child.get("priority") == "primary"]
            if primary_indices and primary_indices[0] > 0:
                suggestions.append(
                    Suggestion(
                        issue_type="disordered_primary_button",
                        severity=DEFAULT_SEVERITY["disordered_primary_button"],
                        location=f"component:{component_id}",
                        suggested_fix="Move the primary action before secondary buttons to align user flow.",
                        confidence=0.4,
                    )
                )
                analysis_log.append(f"primary_order:{component_id}")

    return suggestions


def _approx_contrast_ratio(color_a: str, color_b: str) -> Optional[float]:
    try:
        a = _hex_to_rgb(color_a)
        b = _hex_to_rgb(color_b)
    except ValueError:
        return None
    lum_a = _relative_luminance(a)
    lum_b = _relative_luminance(b)
    lighter = max(lum_a, lum_b)
    darker = min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


def _hex_to_rgb(value: str) -> tuple:
    value = value.strip().lstrip("#")
    if len(value) not in {3, 6}:
        raise ValueError("invalid hex color")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    r = int(value[0:2], 16)
    g = int(value[2:4], 16)
    b = int(value[4:6], 16)
    return r, g, b


def _relative_luminance(rgb: tuple) -> float:
    def adjust(channel: float) -> float:
        channel /= 255.0
        if channel <= 0.03928:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * adjust(r) + 0.7152 * adjust(g) + 0.0722 * adjust(b)


def _elapsed_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000.0, 3)


__all__ = ["analyze_ui"]
