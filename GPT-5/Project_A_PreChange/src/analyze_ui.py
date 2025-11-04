import json, time, math, os
from typing import Any, Dict, List

# Baseline heuristic analyzer for UI/UX issues.
# Focus: missing alt text, low contrast text, generic CTA wording, malformed input handling.

GENERIC_CTA = {"click here", "submit", "go", "ok"}

def _luminance(hex_color: str) -> float:
    if not isinstance(hex_color, str) or not hex_color.startswith('#') or len(hex_color) not in (4,7):
        return 0.0
    if len(hex_color) == 4:
        r = int(hex_color[1]*2,16); g = int(hex_color[2]*2,16); b = int(hex_color[3]*2,16)
    else:
        r = int(hex_color[1:3],16); g = int(hex_color[3:5],16); b = int(hex_color[5:7],16)
    def chan(c: int) -> float:
        c = c/255.0
        return c/12.92 if c <= 0.03928 else ((c+0.055)/1.055)**2.4
    R = chan(r); G = chan(g); B = chan(b)
    return 0.2126*R + 0.7152*G + 0.0722*B

def contrast_ratio(fg: str, bg: str) -> float:
    l1 = _luminance(fg) + 0.05
    l2 = _luminance(bg) + 0.05
    return max(l1,l2)/min(l1,l2) if min(l1,l2) > 0 else 1.0

def analyze(ui_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    start = time.time()
    suggestions: List[Dict[str, Any]] = []

    def add(issue_type, severity, location, suggested_fix, confidence, patch=None):
        suggestions.append({
            "issue_type": issue_type,
            "severity": severity,
            "location": location,
            "suggested_fix": suggested_fix,
            "confidence": confidence,
            "patch": patch,
        })

    def walk(node: Dict[str, Any]):
        node_id = node.get('id') or 'unknown'
        ntype = node.get('type')
        # Missing alt text for images
        if ntype == 'image':
            if not node.get('alt_text') or not isinstance(node.get('alt_text'), str) or not node['alt_text'].strip():
                add('missing_alt','high',node_id,'Add descriptive alt_text field',0.9,None)
        # Low contrast for text components
        if ntype in ('text','button','label'):
            fg = node.get('color', '#000')
            bg = node.get('background', '#fff')
            ratio = contrast_ratio(fg,bg)
            if ratio < 4.5:
                add('low_contrast','medium',node_id,f'Increase contrast (ratio {ratio:.2f} < 4.5)',0.75,None)
            label = node.get('label') or node.get('text')
            if isinstance(label,str) and label.lower().strip() in GENERIC_CTA and ntype == 'button':
                add('unclear_cta','low',node_id,'Use specific action-oriented button label',0.6,None)
        children = node.get('children', [])
        if isinstance(children, list):
            for c in children:
                if isinstance(c, dict):
                    walk(c)
    if not isinstance(ui_json, dict):
        add('malformed_input','high','root','Input JSON must be an object',0.95,None)
    else:
        try:
            walk(ui_json)
        except Exception as e:
            add('processing_error','high','root',f'Exception during traversal: {e}',0.4,None)

    latency = (time.time() - start)*1000.0
    # Add meta suggestion for performance if huge tree
    node_count = sum(1 for _ in suggestions)
    if latency > 50 or node_count > 50:
        add('performance_note','info','root','Consider batching analysis for large trees',0.3,None)
    return suggestions

if __name__ == '__main__':
    sample = {"id":"root","type":"container","children":[{"id":"img1","type":"image"},{"id":"btn1","type":"button","label":"Click here","color":"#777","background":"#888"}]}
    print(json.dumps(analyze(sample), indent=2))
