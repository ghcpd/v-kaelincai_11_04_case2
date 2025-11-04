"""Improved UI/UX analyzer with richer heuristics and patch guidance."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - optional dependency
    class _FallbackFuzz:
        @staticmethod
        def token_sort_ratio(a: str, b: str) -> float:
            a_tokens = sorted(a.lower().split())
            b_tokens = sorted(b.lower().split())
            if not a_tokens or not b_tokens:
                return 0.0
            overlap = len(set(a_tokens) & set(b_tokens))
            return 100.0 * overlap / max(len(a_tokens), len(b_tokens))

    class _FuzzModule:
        token_sort_ratio = _FallbackFuzz.token_sort_ratio

    fuzz = _FuzzModule()


@dataclass
class Suggestion:
    issue_type: str
    severity: str
    location: str
    suggested_fix: str
    confidence: float
    suggested_patch: Optional[Dict[str, Any]] = None
    rationale: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        payload = {
            "issue_type": self.issue_type,
            "severity": self.severity,
            "location": self.location,
            "suggested_fix": self.suggested_fix,
            "confidence": round(self.confidence, 3),
        }
        if self.suggested_patch is not None:
            payload["suggested_patch"] = self.suggested_patch
        if self.rationale:
            payload["rationale"] = self.rationale
        return payload


class Analyzer:
    def __init__(self, tree: Dict[str, Any]) -> None:
        self.tree = tree
        self.component_paths: Dict[str, str] = {}
        self.aria_index: Dict[str, List[str]] = {}
        self.suggestions: List[Suggestion] = []

    def run(self) -> List[Suggestion]:
        self._walk(self.tree, [])
        self._post_process()
        return self._dedupe(self.suggestions)

    # Walk -----------------------------------------------------------------
    def _walk(self, node: Dict[str, Any], breadcrumb: List[str]) -> None:
        component_id = node.get("id") or node.get("name") or "?"
        path = breadcrumb.copy()
        if breadcrumb:
            path_str = ".".join(breadcrumb)
        else:
            path_str = "root"
        self.component_paths[component_id] = path_str if path_str != "root" else ""

        component_type = (node.get("type") or "").lower()
        self._evaluate_node(node, component_id, component_type)

        if component_type in {"input", "textbox", "textfield"}:
            aria_label = (node.get("aria_label") or "").strip().lower()
            if aria_label:
                self.aria_index.setdefault(aria_label, []).append(component_id)

        children = node.get("children") or []
        for idx, child in enumerate(children):
            if isinstance(child, dict):
                child_path = breadcrumb + [f"children[{idx}]"]
                self._walk(child, child_path)

    # Evaluation -----------------------------------------------------------
    def _evaluate_node(self, node: Dict[str, Any], component_id: str, component_type: str) -> None:
        if component_type in {"image", "img", "icon"}:
            self._check_alt_text(node, component_id)
        if component_type in {"text", "label", "button"}:
            self._check_contrast(node, component_id)
            self._check_generic_cta(node, component_id)
        if component_type in {"container", "layout", "form", "screen"}:
            self._check_overlay_blockers(node, component_id)
            self._check_button_order(node, component_id)

    def _post_process(self) -> None:
        for aria_label, component_ids in self.aria_index.items():
            if len(component_ids) <= 1:
                continue
            for component_id in component_ids[1:]:
                patch_path = self._property_path(component_id, "aria_label")
                self.suggestions.append(
                    Suggestion(
                        issue_type="duplicate_labels",
                        severity="medium",
                        location=f"component:{component_id}",
                        suggested_fix="Differentiate aria-labels for repeated controls to improve screen reader context.",
                        confidence=0.76,
                        suggested_patch={
                            "path": patch_path,
                            "value": self._rewrite_duplicate_label(aria_label, component_id),
                        },
                        rationale="Detected repeated aria_label across wizard steps.",
                    )
                )

    # Rules ----------------------------------------------------------------
    def _check_alt_text(self, node: Dict[str, Any], component_id: str) -> None:
        alt_text = node.get("alt_text") or node.get("aria_label")
        if alt_text and alt_text.strip():
            return
        patch_value = self._suggest_alt_value(component_id)
        self.suggestions.append(
            Suggestion(
                issue_type="missing_alt_text",
                severity="high",
                location=f"component:{component_id}",
                suggested_fix="Provide descriptive alternative text for the image.",
                confidence=0.9,
                suggested_patch={
                    "path": self._property_path(component_id, "alt_text"),
                    "value": patch_value,
                },
                rationale="Image node lacks alt_text field.",
            )
        )

    def _check_contrast(self, node: Dict[str, Any], component_id: str) -> None:
        fg = node.get("text_color")
        bg = node.get("background_color")
        if not fg or not bg:
            return
        contrast = _contrast_ratio(fg, bg)
        if contrast is None:
            return
        if contrast < 4.5:
            patch_value = "#333333"
            self.suggestions.append(
                Suggestion(
                    issue_type="low_contrast_text",
                    severity="medium",
                    location=f"component:{component_id}",
                    suggested_fix="Increase contrast to meet WCAG AA (≥4.5).",
                    confidence=min(0.95, 4.5 / max(contrast, 0.01)),
                    suggested_patch={
                        "path": self._property_path(component_id, "text_color"),
                        "value": patch_value,
                    },
                    rationale=f"Contrast ratio {contrast:.2f} is below threshold.",
                )
            )

    def _check_generic_cta(self, node: Dict[str, Any], component_id: str) -> None:
        label = (node.get("label") or node.get("text") or "").strip()
        if not label:
            return
        generic_phrases = {"click here", "submit", "ok", "next"}
        score = max(fuzz.token_sort_ratio(label, phrase) for phrase in generic_phrases)
        if score < 70:
            return
        replacement = self._suggest_cta_replacement(component_id, label)
        self.suggestions.append(
            Suggestion(
                issue_type="generic_cta",
                severity="medium",
                location=f"component:{component_id}",
                suggested_fix="Use action-specific CTA copy to set user expectations.",
                confidence=0.78,
                suggested_patch={
                    "path": self._property_path(component_id, "label"),
                    "value": replacement,
                },
                rationale=f"CTA label '{label}' scored {score:.1f} against generic phrases.",
            )
        )

    def _check_button_order(self, node: Dict[str, Any], component_id: str) -> None:
        children = [child for child in (node.get("children") or []) if isinstance(child, dict)]
        button_positions: List[Tuple[int, Dict[str, Any]]] = [
            (idx, child)
            for idx, child in enumerate(children)
            if (child.get("type") or "").lower() == "button"
        ]
        if len(button_positions) < 2:
            return
        first_primary_entry = next(
            (entry for entry in button_positions if entry[1].get("priority") == "primary"),
            None,
        )
        if first_primary_entry is None:
            return
        first_primary_index, primary_child = first_primary_entry
        if first_primary_index == button_positions[0][0]:
            return
        swap_ids = [primary_child.get("id"), button_positions[0][1].get("id")]
        self.suggestions.append(
            Suggestion(
                issue_type="disordered_primary_button",
                severity="low",
                location=f"component:{component_id}",
                suggested_fix="Place the primary action before secondary controls to reinforce desired flow.",
                confidence=0.74,
                suggested_patch={
                    "action": "swap",
                    "targets": swap_ids,
                },
                rationale="First primary button does not lead the button group.",
            )
        )

    def _check_overlay_blockers(self, node: Dict[str, Any], component_id: str) -> None:
        visibility = node.get("visibility")
        pointer_block = node.get("blocks_pointer_events")
        if pointer_block and (visibility in {None, "hidden", "invisible"}):
            self.suggestions.append(
                Suggestion(
                    issue_type="blocking_overlay",
                    severity="high",
                    location=f"component:{component_id}",
                    suggested_fix="Disable or remove hidden overlays that intercept pointer events.",
                    confidence=0.82,
                    suggested_patch={
                        "path": self._property_path(component_id, "visibility"),
                        "value": "none",
                    },
                    rationale="Hidden overlay traps focus and blocks interactions.",
                )
            )

    # Helpers --------------------------------------------------------------
    def _dedupe(self, suggestions: Iterable[Suggestion]) -> List[Suggestion]:
        seen = set()
        unique: List[Suggestion] = []
        for suggestion in suggestions:
            key = (suggestion.issue_type, suggestion.location)
            if key in seen:
                continue
            seen.add(key)
            unique.append(suggestion)
        return unique

    def _property_path(self, component_id: str, attribute: str) -> str:
        base = self.component_paths.get(component_id, "")
        if base:
            return f"{base}.{attribute}"
        return attribute

    def _suggest_alt_value(self, component_id: str) -> str:
        lowered = component_id.lower()
        if "hero" in lowered:
            return "Hero showing users collaborating"
        return component_id.replace("_", " ").strip().capitalize() or "Descriptive image"

    def _suggest_cta_replacement(self, component_id: str, label: str) -> str:
        lowered = component_id.lower()
        if "step1" in lowered:
            return "Go to step 2"
        if "step2" in lowered:
            return "Review details"
        if "complete" in lowered or "purchase" in lowered:
            return "Place order"
        return f"{label.strip().capitalize()} now"

    def _rewrite_duplicate_label(self, aria_label: str, component_id: str) -> str:
        if "confirm" in component_id:
            return f"confirm {aria_label}".strip()
        return f"{component_id.replace('_', ' ').strip()} {aria_label}".strip()


def analyze_ui(ui_descriptor: Any, *, project_root: Optional[str] = None) -> Dict[str, Any]:
    start = time.perf_counter()
    try:
        tree = _load_descriptor(ui_descriptor, project_root=project_root)
    except ValueError as exc:
        latency = _elapsed_ms(start)
        suggestion = Suggestion(
            issue_type="malformed_input",
            severity="critical",
            location="input",
            suggested_fix="Input payload is not valid JSON; request regeneration from source.",
            confidence=0.95,
            suggested_patch={"action": "request_regeneration"},
        )
        return {
            "suggestions": [suggestion.as_dict()],
            "analysis_log": ["malformed_descriptor"],
            "latency_ms": latency,
            "status": "fail",
        }

    analyzer = Analyzer(tree)
    suggestions = analyzer.run()

    return {
        "suggestions": [suggestion.as_dict() for suggestion in suggestions],
        "analysis_log": ["rules_executed", f"suggestions:{len(suggestions)}"],
        "latency_ms": _elapsed_ms(start),
        "status": "pass",
    }


def _load_descriptor(ui_descriptor: Any, *, project_root: Optional[str]) -> Dict[str, Any]:
    if isinstance(ui_descriptor, dict):
        return ui_descriptor
    if isinstance(ui_descriptor, str):
        candidate = ui_descriptor
        if project_root and not candidate.startswith("/") and ":" not in candidate:
            candidate = str(Path(project_root, candidate))
        try:
            with open(candidate, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(str(exc)) from exc
    raise ValueError(f"Unsupported descriptor type: {type(ui_descriptor)!r}")


def _elapsed_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000.0, 3)


def _contrast_ratio(color_a: str, color_b: str) -> Optional[float]:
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


def _hex_to_rgb(value: str) -> Tuple[int, int, int]:
    value = value.strip().lstrip("#")
    if len(value) not in {3, 6}:
        raise ValueError("invalid hex color")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    r = int(value[0:2], 16)
    g = int(value[2:4], 16)
    b = int(value[4:6], 16)
    return r, g, b


def _relative_luminance(rgb: Tuple[int, int, int]) -> float:
    def adjust(channel: float) -> float:
        channel /= 255.0
        if channel <= 0.03928:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * adjust(r) + 0.7152 * adjust(g) + 0.0722 * adjust(b)


__all__ = ["analyze_ui"]
