"""Turn a textual edit request and an SVG inventory into explicit edit operations."""
from __future__ import annotations

import re


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().strip('"“”\'').lower()


def _find_text(inv, value):
    key = _norm(value)
    for item in inv.get("texts", []):
        if _norm(item.get("text")) == key:
            return item
    # Allow a substring match only when it is unique.
    matches = [item for item in inv.get("texts", []) if key and key in _norm(item.get("text"))]
    return matches[0] if len(matches) == 1 else None


def _find_arrow(inv, a, b):
    ka, kb = _norm(a), _norm(b)
    for item in inv.get("shapes", []):
        if not (item.get("marker_end") or item.get("marker_start")):
            continue
        ns = _norm((item.get("near_start") or {}).get("text"))
        ne = _norm((item.get("near_end") or {}).get("text"))
        if (ns == ka and ne == kb) or (ns == kb and ne == ka):
            return item
    return None


def plan(task_text, inv):
    ops, unmatched = [], []
    text = str(task_text or "")
    # Replacement requests.
    patterns = [
        r"(?:replace|change)\s+[\"“']?(.+?)[\"”']?\s+(?:with|to)\s+[\"“']?(.+?)[\"”']?(?=[.;\n]|$)",
        r"(?:将|把)\s*[\"“]?(.+?)[\"”]?\s*(?:改为|改成|替换为)\s*[\"“]?(.+?)[\"”]?(?=[。；\n]|$)",
    ]
    seen = set()
    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            old, new = m.group(1).strip(), m.group(2).strip()
            key = (_norm(old), _norm(new))
            if key in seen:
                continue
            seen.add(key)
            target = _find_text(inv, old)
            if target:
                ops.append({"op": "replace_text", "id": target["id"], "old": target["text"], "new": new})
            else:
                unmatched.append({"request": m.group(0), "reason": "text not found in SVG inventory"})
    # Arrow direction requests.
    for m in re.finditer(r"reverse\s+(?:the\s+)?arrow\s+(?:between\s+)?(.+?)\s+(?:and|to)\s+(.+?)(?=[.;\n]|$)", text, re.I):
        a, b = m.group(1).strip(), m.group(2).strip()
        arrow = _find_arrow(inv, a, b)
        if arrow:
            ops.append({"op": "reverse_arrow", "id": arrow["id"], "between": [a, b]})
        else:
            unmatched.append({"request": m.group(0), "reason": "matching arrow not found"})
    for m in re.finditer(r"(.+?)\s*(?:→|->)\s*(.+?)\s*(?:should be|should read|应改为|改成)\s*(.+?)\s*(?:→|->)\s*(.+?)(?=[.;\n]|$)", text, re.I):
        a, b, c, d = [x.strip() for x in m.groups()]
        if _norm(a) == _norm(d) and _norm(b) == _norm(c):
            arrow = _find_arrow(inv, a, b)
            if arrow:
                ops.append({"op": "reverse_arrow", "id": arrow["id"], "between": [a, b]})
                continue
        unmatched.append({"request": m.group(0), "reason": "arrow reversal pattern did not match an arrow"})
    # Move requests.
    for m in re.finditer(r"move\s+[\"“']?(.+?)[\"”']?\s+(up|down|left|right)(?:\s+by)?\s+(\d+(?:\.\d+)?)", text, re.I):
        label, direction, amount = m.group(1).strip(), m.group(2).lower(), float(m.group(3))
        target = _find_text(inv, label)
        if not target:
            unmatched.append({"request": m.group(0), "reason": "text not found for move"})
            continue
        dx = -amount if direction == "left" else amount if direction == "right" else 0
        dy = -amount if direction == "up" else amount if direction == "down" else 0
        ops.append({"op": "move", "id": target["id"], "dx": dx, "dy": dy})
    return {"ops": ops, "unmatched": unmatched, "count": len(ops)}
