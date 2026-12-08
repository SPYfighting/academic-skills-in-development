"""Inventory an editable SVG so an agent can target real text and arrow ids."""
from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)


def _q(tag):
    return "{%s}%s" % (NS, tag)


def _norm(s):
    return " ".join((s or "").split()).strip()


def _num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _path_points(d):
    """Return (start, end) for the most common SVG path commands."""
    tokens = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", d or "")
    i = 0
    cur = (0.0, 0.0)
    start = None
    last = (0.0, 0.0)
    cmd = None
    while i < len(tokens):
        if re.match(r"[A-Za-z]", tokens[i]):
            cmd = tokens[i]
            i += 1
            if cmd in ("Z", "z"):
                continue
        if cmd is None:
            break
        rel = cmd.islower()
        c = cmd.upper()
        try:
            if c == "M":
                x, y = float(tokens[i]), float(tokens[i + 1]); i += 2
                cur = (cur[0] + x, cur[1] + y) if rel else (x, y)
                if start is None:
                    start = cur
                last = cur
                cmd = "l" if rel else "L"  # subsequent pairs are line commands
            elif c == "L":
                x, y = float(tokens[i]), float(tokens[i + 1]); i += 2
                cur = (cur[0] + x, cur[1] + y) if rel else (x, y)
                last = cur
            elif c == "H":
                x = float(tokens[i]); i += 1
                cur = (cur[0] + x if rel else x, cur[1])
                last = cur
            elif c == "V":
                y = float(tokens[i]); i += 1
                cur = (cur[0], cur[1] + y if rel else y)
                last = cur
            elif c in ("C", "S", "Q"):
                groups = 3 if c == "C" else 2
                for _ in range(groups):
                    x, y = float(tokens[i]), float(tokens[i + 1]); i += 2
                    cur = (cur[0] + x, cur[1] + y) if rel else (x, y)
                last = cur
            elif c == "T":
                x, y = float(tokens[i]), float(tokens[i + 1]); i += 2
                cur = (cur[0] + x, cur[1] + y) if rel else (x, y)
                last = cur
            elif c == "A":
                vals = [float(tokens[i + k]) for k in range(7)]; i += 7
                cur = (cur[0] + vals[5], cur[1] + vals[6]) if rel else (vals[5], vals[6])
                last = cur
            else:
                i += 1
        except (IndexError, ValueError):
            break
    return (start or last), last


def _shape_bbox(el):
    tag = el.tag.split("}")[-1]
    if tag == "rect":
        x, y = _num(el.get("x")), _num(el.get("y"))
        return (x, y, x + _num(el.get("width")), y + _num(el.get("height")))
    if tag == "circle":
        cx, cy, r = _num(el.get("cx")), _num(el.get("cy")), _num(el.get("r"))
        return (cx - r, cy - r, cx + r, cy + r)
    if tag == "ellipse":
        cx, cy = _num(el.get("cx")), _num(el.get("cy"))
        rx, ry = _num(el.get("rx")), _num(el.get("ry"))
        return (cx - rx, cy - ry, cx + rx, cy + ry)
    if tag in ("polygon", "polyline"):
        pts = re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", el.get("points") or "")
        pairs = [(float(pts[i]), float(pts[i + 1])) for i in range(0, len(pts) - 1, 2)]
        if pairs:
            xs, ys = [p[0] for p in pairs], [p[1] for p in pairs]
            return (min(xs), min(ys), max(xs), max(ys))
    return None


def _label_positions(root):
    labels, text_els = [], []
    for idx, t in enumerate(root.iter(_q("text")), 1):
        text = _norm("".join(t.itertext()))
        if not text:
            continue
        x = _num(t.get("x"))
        y = _num(t.get("y"))
        if (x == 0 and y == 0):
            tspan = t.find(_q("tspan"))
            if tspan is not None:
                x, y = _num(tspan.get("x")), _num(tspan.get("y"))
        labels.append({
            "id": t.get("id") or "text-%d" % idx,
            "text": text,
            "x": x, "y": y,
            "font_size": _num(t.get("font-size"), None),
            "fill": t.get("fill"),
            "anchor": t.get("text-anchor"),
            "parent_id": None,
            "is_node_label": False,
        })
        text_els.append(t)

    parent_of = {child: parent for parent in root.iter() for child in parent}
    node_boxes = []
    for tag in ("rect", "circle", "ellipse", "polygon", "polyline"):
        for el in root.iter(_q(tag)):
            box = _shape_bbox(el)
            if box:
                w, h = box[2] - box[0], box[3] - box[1]
                if 0 < w <= 260 and 0 < h <= 120 and w * h <= 20000:
                    node_boxes.append(box)

    for lab, t in zip(labels, text_els):
        # 1) Prefer explicit semantic ancestry: <g id="entity-..."> or a node-like id.
        explicit = False
        p = parent_of.get(t)
        while p is not None:
            pid = (p.get("id") or "").lower()
            if p.get("data-entity-id") or pid.startswith("entity-") or "node" in pid or pid.startswith("box") or "shape" in pid:
                explicit = True
                break
            p = parent_of.get(p)
        # 2) Fallback: inside a small shape and at node-label size (edge labels are smaller).
        fs = lab.get("font_size") or 0
        contained = any(b[0] - 8 <= lab["x"] <= b[2] + 8 and b[1] - 8 <= lab["y"] <= b[3] + 8 for b in node_boxes)
        lab["is_node_label"] = explicit or (contained and fs >= 12)
        parent = parent_of.get(t)
        lab["parent_id"] = parent.get("id") if parent is not None else None
    return labels


def _nearest(labels, point, max_distance=140):
    candidates = [lab for lab in labels if lab.get("is_node_label")] or list(labels)
    best = None
    for lab in candidates:
        d = math.hypot(lab["x"] - point[0], lab["y"] - point[1])
        if d <= max_distance and (best is None or d < best[0]):
            best = (d, lab)
    if best:
        return {"id": best[1]["id"], "text": best[1]["text"], "distance": round(best[0], 2)}
    return None


def _ensure_ids(root):
    existing = {el.get("id") for el in root.iter() if el.get("id")}
    counters = {}
    for tag in ("text", "path", "line", "polyline", "polygon", "g"):
        for el in root.iter(_q(tag)):
            if el.get("id"):
                continue
            counters[tag] = counters.get(tag, 0) + 1
            candidate = "%s-%d" % (tag, counters[tag])
            while candidate in existing:
                counters[tag] += 1
                candidate = "%s-%d" % (tag, counters[tag])
            el.set("id", candidate)
            existing.add(candidate)


def inventory(svg_path, prepared_svg=None):
    tree = ET.parse(str(svg_path))
    root = tree.getroot()
    _ensure_ids(root)
    labels = _label_positions(root)
    shapes = []
    idx = 0
    for tag in ("path", "line", "polyline", "polygon"):
        for el in root.iter(_q(tag)):
            idx += 1
            item = {
                "id": el.get("id") or "%s-%d" % (tag, idx),
                "tag": tag,
                "marker_start": el.get("marker-start"),
                "marker_end": el.get("marker-end"),
                "stroke": el.get("stroke"),
                "parent_id": None,
            }
            if tag == "path":
                start, end = _path_points(el.get("d"))
                item["d"] = el.get("d")
            elif tag == "line":
                start = (_num(el.get("x1")), _num(el.get("y1")))
                end = (_num(el.get("x2")), _num(el.get("y2")))
            else:
                pts = re.findall(r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", el.get("points") or "")
                pairs = [(float(pts[i]), float(pts[i + 1])) for i in range(0, len(pts) - 1, 2)]
                start, end = (pairs[0] if pairs else (0, 0)), (pairs[-1] if pairs else (0, 0))
            item["start"] = [round(start[0], 2), round(start[1], 2)]
            item["end"] = [round(end[0], 2), round(end[1], 2)]
            item["near_start"] = _nearest(labels, start)
            item["near_end"] = _nearest(labels, end)
            shapes.append(item)
    groups = []
    for g in root.iter(_q("g")):
        if g.get("id"):
            groups.append({"id": g.get("id"), "child_ids": [c.get("id") for c in g.iter() if c.get("id")][:40]})
    if prepared_svg:
        Path(prepared_svg).parent.mkdir(parents=True, exist_ok=True)
        tree.write(str(prepared_svg), encoding="utf-8", xml_declaration=True)
    return {
        "svg": str(svg_path),
        "prepared_svg": str(prepared_svg) if prepared_svg else None,
        "canvas": {"width": root.get("width"), "height": root.get("height"), "viewBox": root.get("viewBox")},
        "texts": labels,
        "shapes": shapes,
        "groups": groups,
        "counts": {"texts": len(labels), "shapes": len(shapes), "groups": len(groups)},
    }
