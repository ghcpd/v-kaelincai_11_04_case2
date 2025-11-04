import json, time, math, os
from typing import Any, Dict, List, Tuple
try:
    from PIL import Image
except ImportError:  # Pillow might not be installed yet
    Image = None  # type: ignore
try:
    import pytesseract  # optional OCR
except ImportError:
    pytesseract = None  # type: ignore

GENERIC_CTA = {"click here", "submit", "go", "ok"}
DESTRUCTIVE_HINTS = {"delete", "remove", "destroy"}

# Improved analyzer adds:
# - Patch suggestions with explicit JSON modifications
# - Button ordering heuristic (destructive last)
# - Color contrast + recommended accessible color
# - OCR fallback for text in images (if alt missing)
# - Dedupe similar suggestions by (issue_type, location)
# - Robust malformed input handling
# - Confidence adjustments based on multiple signals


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

def recommend_color(bg: str) -> str:
    # Simple heuristic: choose black or white for max contrast
    return '#000000' if contrast_ratio('#000000', bg) >= contrast_ratio('#FFFFFF', bg) else '#FFFFFF'

Suggestion = Dict[str, Any]


def _add(suggestions: List[Suggestion], issue_type: str, severity: str, location: str, suggested_fix: str, confidence: float, patch: Any = None):
    suggestions.append({
        'issue_type': issue_type,
        'severity': severity,
        'location': location,
        'suggested_fix': suggested_fix,
        'confidence': confidence,
        'patch': patch,
    })


def analyze(ui_json: Dict[str, Any]) -> List[Suggestion]:
    start = time.time()
    suggestions: List[Suggestion] = []

    if not isinstance(ui_json, dict):
        _add(suggestions,'malformed_input','high','root','Input JSON must be an object',0.95,{"replace_root_with_object": True})
        return suggestions

    # Gather buttons at root to evaluate ordering
    root_buttons: List[Tuple[str,str]] = []  # (id, label)

    def walk(node: Dict[str, Any]):
        node_id = node.get('id') or 'unknown'
        ntype = node.get('type')
        if ntype == 'image':
            alt = node.get('alt_text')
            if not alt or not isinstance(alt, str) or not alt.strip():
                ocr_text = None
                if Image and pytesseract and isinstance(node.get('path'), str) and os.path.exists(node['path']):
                    try:
                        img = Image.open(node['path'])
                        ocr_text = pytesseract.image_to_string(img).strip() or None
                    except Exception:
                        ocr_text = None
                desc = ocr_text or 'Provide descriptive alt text for the image content'
                _add(suggestions,'missing_alt','high',node_id,'Add alt_text describing image',0.92,{"set": {"id": node_id, "alt_text": desc}})
        if ntype in ('text','button','label'):
            fg = node.get('color', '#000')
            bg = node.get('background', '#fff')
            ratio = contrast_ratio(fg,bg)
            if ratio < 4.5:
                new_color = recommend_color(bg)
                _add(suggestions,'low_contrast','medium',node_id,f'Increase contrast (ratio {ratio:.2f} < 4.5)',0.78,{"update": {"id": node_id, "color": new_color}})
            label = node.get('label') or node.get('text') or ''
            if ntype == 'button' and isinstance(label,str):
                lower = label.lower().strip()
                if lower in GENERIC_CTA:
                    _add(suggestions,'unclear_cta','low',node_id,'Use specific action verb (e.g., "Save changes")',0.65,{"update": {"id": node_id, "label": "Save changes"}})
                root_buttons.append((node_id, lower))
        # Recurse
        children = node.get('children', [])
        if isinstance(children, list):
            for c in children:
                if isinstance(c, dict):
                    walk(c)
                else:
                    _add(suggestions,'malformed_child','medium',node_id,'Child is not an object',0.55,{"remove_child": True})

    try:
        walk(ui_json)
    except Exception as e:
        _add(suggestions,'processing_error','high','root',f'Traversal failed: {e}',0.40,{"skip": True})

    # Button ordering heuristic: destructive last
    destructive_ids = [bid for bid,label in root_buttons if any(h in label for h in DESTRUCTIVE_HINTS)]
    if destructive_ids and root_buttons:
        # If destructive appears before a non-destructive
        first_destructive_index = next((i for i,(bid,lbl) in enumerate(root_buttons) if bid in destructive_ids), None)
        last_index = len(root_buttons)-1
        if first_destructive_index is not None and first_destructive_index != last_index:
            _add(suggestions,'button_order','medium','root','Move destructive action button to last position',0.7,{"reorder": {"button_id": root_buttons[first_destructive_index][0], "to_index": last_index}})

    # Dedupe
    dedup: Dict[Tuple[str,str], Suggestion] = {}
    for s in suggestions:
        key = (s['issue_type'], s['location'])
        if key not in dedup:
            dedup[key] = s
        else:
            # Keep higher confidence; merge patch if missing
            if s['confidence'] > dedup[key]['confidence']:
                if dedup[key].get('patch') and not s.get('patch'):
                    s['patch'] = dedup[key]['patch']
                dedup[key] = s
    suggestions = list(dedup.values())

    latency_ms = (time.time() - start)*1000.0
    _add(suggestions,'latency','info','root',f'Processed in {latency_ms:.1f} ms',0.3,None)

    return suggestions

if __name__ == '__main__':
    sample = {"id":"root","type":"container","children":[{"id":"img1","type":"image"},{"id":"btn1","type":"button","label":"Click here","color":"#777","background":"#888"},{"id":"btn2","type":"button","label":"Delete","color":"#555","background":"#fafafa"}]}
    print(json.dumps(analyze(sample), indent=2))
