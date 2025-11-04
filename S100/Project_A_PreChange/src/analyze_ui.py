"""Baseline UI/UX analyzer for accessibility and usability issues.

This module implements a lightweight, rule-based pipeline that inspects structured
UI JSON documents and returns actionable suggestions. It is intentionally simple
and serves as the "before" snapshot for the improvement study.
"""
from __future__ import annotations

import json
import math
import os
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional


@dataclass
class Suggestion:
    issue_type: str
    severity: str
    location: Dict[str, Any]
    suggested_fix: Dict[str, Any]
    confidence: float
    description: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "issue_type": self.issue_type,
            "severity": self.severity,
            "location": self.location,
            "suggested_fix": self.suggested_fix,
            "confidence": round(self.confidence, 3),
            "description": self.description,
            "metadata": self.metadata,
        }


class UIAnalyzer:
    """Simple heuristic-based analyzer for UI JSON payloads."""

    def __init__(self) -> None:
        self._contrast_threshold = 3.0  # WCAG AA approximated for baseline

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------
    def analyze(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the input payload and return structured suggestions.

        The payload is expected to include one of the following:
        - ``{"type": "json", "path": "..."}``
        - ``{"type": "json", "value": {...}}``

        Returns a dictionary with keys ``suggestions``, ``status``, ``latency_ms``
        and ``errors``.
        """
        start = time.perf_counter()
        errors: List[str] = []

        try:
            document = self._load_payload(payload)
        except ValueError as exc:  # malformed input
            latency_ms = (time.perf_counter() - start) * 1000
            return {
                "status": "fail",
                "suggestions": [
                    Suggestion(
                        issue_type="invalid_input",
                        severity="critical",
                        location={"component_id": None},
                        suggested_fix={"action": "provide_well_formed_json"},
                        confidence=0.2,
                        description=str(exc),
                        metadata={"raw_payload": payload},
                    ).to_dict()
                ],
                "errors": [str(exc)],
                "latency_ms": round(latency_ms, 2),
            }

        suggestions: List[Suggestion] = []
        suggestions.extend(self._detect_missing_accessibility(document))
        suggestions.extend(self._detect_low_contrast(document))
        suggestions.extend(self._detect_confusing_button_order(document))
        suggestions.extend(self._detect_hidden_elements(document))

        latency_ms = (time.perf_counter() - start) * 1000
        status = "pass" if suggestions else "warning"

        return {
            "status": status,
            "suggestions": [s.to_dict() for s in suggestions],
            "errors": errors,
            "latency_ms": round(latency_ms, 2),
        }

    # ------------------------------------------------------------------
    # internal helpers
    # ------------------------------------------------------------------
    def _load_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        payload_type = payload.get("type")
        if payload_type != "json":
            raise ValueError("baseline analyzer supports only JSON inputs")

        if "value" in payload:
            document = payload["value"]
        elif "path" in payload:
            document = self._read_json_file(payload["path"])
        else:
            raise ValueError("payload must include either 'path' or 'value'")

        if not isinstance(document, dict):
            raise ValueError("JSON payload must decode to an object")

        document.setdefault("components", [])
        return document

    def _read_json_file(self, path: str) -> Dict[str, Any]:
        candidate_paths = []
        if os.path.isabs(path):
            candidate_paths.append(path)
        else:
            base_dir = os.path.dirname(__file__)
            repository_root = os.path.abspath(os.path.join(base_dir, "..", ".."))
            candidate_paths.append(os.path.join(base_dir, "..", "data", os.path.basename(path)))
            candidate_paths.append(os.path.join(repository_root, path))
            candidate_paths.append(os.path.join(base_dir, "..", path))
            candidate_paths.append(os.path.join(base_dir, path))
            candidate_paths.append(os.path.join(os.getcwd(), path))

        last_error: Optional[Exception] = None
        for candidate in candidate_paths:
            candidate = os.path.abspath(candidate)
            if not os.path.exists(candidate):
                continue
            try:
                with open(candidate, "r", encoding="utf-8") as handle:
                    return json.load(handle)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON file '{path}': {exc.msg} at line {exc.lineno}"
                ) from exc
            except OSError as exc:  # pragma: no cover - file system transient issues
                last_error = exc
                continue

        if last_error:
            raise ValueError(f"Unable to open input file '{path}': {last_error.strerror}")
        raise ValueError(f"Input JSON file '{path}' not found. Checked: {candidate_paths}")

    # detection routines ------------------------------------------------
    def _detect_missing_accessibility(self, document: Dict[str, Any]) -> Iterable[Suggestion]:
        components = document.get("components", [])
        for comp in self._walk_components(components):
            if comp.get("type") == "image" and not comp.get("accessibility_label"):
                yield Suggestion(
                    issue_type="missing_alt_text",
                    severity="high",
                    location={"component_id": comp.get("id"), "frame": comp.get("frame")},
                    suggested_fix={
                        "action": "add_accessibility_label",
                        "fields": {"accessibility_label": "<describe image>"},
                    },
                    confidence=0.8,
                    description="Image components require meaningful accessibility labels for screen readers.",
                    metadata={"component": comp.get("id"), "source": comp.get("source")},
                )

    def _detect_low_contrast(self, document: Dict[str, Any]) -> Iterable[Suggestion]:
        components = document.get("components", [])
        for comp in self._walk_components(components):
            if comp.get("type") != "text":
                continue
            style = comp.get("style", {})
            fg = style.get("color")
            bg = style.get("background_color")
            if fg and bg:
                ratio = self._contrast_ratio(fg, bg)
                if ratio is not None and ratio < self._contrast_threshold:
                    yield Suggestion(
                        issue_type="low_contrast_text",
                        severity="medium",
                        location={"component_id": comp.get("id"), "frame": comp.get("frame")},
                        suggested_fix={
                            "action": "adjust_colors",
                            "fields": {
                                "color": self._recommend_high_contrast(fg, bg),
                                "target_ratio": 4.5,
                            },
                        },
                        confidence=0.6,
                        description=f"Text color contrast ratio {ratio:.2f} is below recommended 4.5.",
                        metadata={"current_ratio": ratio},
                    )

    def _detect_confusing_button_order(self, document: Dict[str, Any]) -> Iterable[Suggestion]:
        buttons = [comp for comp in self._walk_components(document.get("components", [])) if comp.get("type") == "button"]
        primary_buttons = [btn for btn in buttons if btn.get("role") == "primary"]
        destructive_buttons = [btn for btn in buttons if btn.get("role") == "destructive"]

        if len(primary_buttons) > 1:
            # baseline rule: highlight multiple primary buttons with identical labels.
            labels = {}
            for btn in primary_buttons:
                label = btn.get("label")
                labels.setdefault(label, []).append(btn)
            for label, group in labels.items():
                if len(group) > 1:
                    affected = [btn.get("id") for btn in group]
                    yield Suggestion(
                        issue_type="duplicate_primary_cta",
                        severity="medium",
                        location={"component_ids": affected},
                        suggested_fix={
                            "action": "differentiate_primary_cta",
                            "fields": {"labels": [f"Primary option {i+1}" for i in range(len(group))]},
                        },
                        confidence=0.55,
                        description=f"Multiple primary calls-to-action share the label '{label}'.",
                        metadata={"duplicate_count": len(group)},
                    )

        if destructive_buttons and primary_buttons:
            # ensure destructive button is not left of primary (smaller x coordinate)
            for dest in destructive_buttons:
                dest_frame = dest.get("frame") or {}
                dest_x = (dest_frame or {}).get("x")
                for primary in primary_buttons:
                    primary_frame = primary.get("frame") or {}
                    primary_x = primary_frame.get("x")
                    if dest_x is not None and primary_x is not None and dest_x < primary_x:
                        yield Suggestion(
                            issue_type="destructive_before_primary",
                            severity="high",
                            location={"destructive_id": dest.get("id"), "primary_id": primary.get("id")},
                            suggested_fix={
                                "action": "swap_button_order",
                                "details": "Place the destructive action to the right of the primary CTA to reduce accidental clicks.",
                            },
                            confidence=0.5,
                            description="Destructive action appears before the primary button in visual order.",
                            metadata={"destructive_x": dest_x, "primary_x": primary_x},
                        )

    def _detect_hidden_elements(self, document: Dict[str, Any]) -> Iterable[Suggestion]:
        overlays = [comp for comp in self._walk_components(document.get("components", [])) if comp.get("type") in {"overlay", "modal"}]
        buttons = [comp for comp in self._walk_components(document.get("components", [])) if comp.get("type") == "button"]

        for overlay in overlays:
            o_frame = overlay.get("frame") or {}
            for button in buttons:
                b_frame = button.get("frame") or {}
                if self._intersects(o_frame, b_frame):
                    yield Suggestion(
                        issue_type="interactive_blocked",
                        severity="high",
                        location={
                            "blocking_component": overlay.get("id"),
                            "blocked_component": button.get("id"),
                        },
                        suggested_fix={
                            "action": "adjust_z_index_or_position",
                            "details": "Ensure overlays dismiss or avoid covering interactive controls.",
                        },
                        confidence=0.65,
                        description="Overlay is positioned on top of an interactive element.",
                        metadata={"blocking_frame": o_frame, "blocked_frame": b_frame},
                    )

    # utility helpers ---------------------------------------------------
    def _walk_components(self, components: Iterable[Dict[str, Any]]) -> Iterable[Dict[str, Any]]:
        for comp in components or []:
            yield comp
            if isinstance(comp, dict) and comp.get("children"):
                yield from self._walk_components(comp.get("children"))

    def _contrast_ratio(self, fg_hex: str, bg_hex: str) -> Optional[float]:
        try:
            fg_rgb = self._hex_to_rgb(fg_hex)
            bg_rgb = self._hex_to_rgb(bg_hex)
        except ValueError:
            return None
        l1 = self._relative_luminance(fg_rgb)
        l2 = self._relative_luminance(bg_rgb)
        lighter = max(l1, l2)
        darker = min(l1, l2)
        return (lighter + 0.05) / (darker + 0.05)

    def _recommend_high_contrast(self, fg_hex: str, bg_hex: str) -> str:
        try:
            fg_rgb = self._hex_to_rgb(fg_hex)
        except ValueError:
            return "#000000"
        luminance = self._relative_luminance(fg_rgb)
        return "#000000" if luminance > 0.5 else "#ffffff"

    def _hex_to_rgb(self, color: str) -> tuple:
        if not isinstance(color, str) or not color.startswith("#") or len(color) not in {4, 7}:
            raise ValueError("color must be #RGB or #RRGGBB")
        if len(color) == 4:
            r, g, b = (int(ch * 2, 16) for ch in color[1:])
        else:
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
        return (r, g, b)

    def _relative_luminance(self, rgb: tuple) -> float:
        def channel(value: int) -> float:
            norm = value / 255
            return norm / 12.92 if norm <= 0.03928 else ((norm + 0.055) / 1.055) ** 2.4

        r, g, b = rgb
        return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)

    def _intersects(self, a: Dict[str, Any], b: Dict[str, Any]) -> bool:
        if not a or not b:
            return False
        ax1, ay1 = a.get("x", 0), a.get("y", 0)
        ax2, ay2 = ax1 + a.get("width", 0), ay1 + a.get("height", 0)
        bx1, by1 = b.get("x", 0), b.get("y", 0)
        bx2, by2 = bx1 + b.get("width", 0), by1 + b.get("height", 0)
        horizontal = ax1 < bx2 and ax2 > bx1
        vertical = ay1 < by2 and ay2 > by1
        return horizontal and vertical


def analyze(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Convenience wrapper used by tests."""
    analyzer = UIAnalyzer()
    return analyzer.analyze(payload)


__all__ = ["analyze", "UIAnalyzer", "Suggestion"]
