"""Deterministic SVG renderer for source-bound relationship schematics."""
from __future__ import annotations

import math
from xml.sax.saxutils import escape

from chart import render_chart

# Approximate Arial/Helvetica advance widths at 1 pt, for layout and overflow checks.
_W = {
    " ": 0.28, "!": 0.28, '"': 0.36, "#": 0.56, "$": 0.56, "%": 0.89, "&": 0.67,
    "'": 0.19, "(": 0.33, ")": 0.33, "*": 0.39, "+": 0.58, ",": 0.28, "-": 0.33,
    ".": 0.28, "/": 0.28, ":": 0.28, ";": 0.28, "<": 0.58, "=": 0.58, ">": 0.58,
    "?": 0.56, "@": 1.02, "[": 0.28, "\\": 0.28, "]": 0.28, "^": 0.47, "_": 0.56,
    "`": 0.33, "{": 0.33, "|": 0.26, "}": 0.33, "~": 0.58,
}
for _c in "abcdefghijklmnopqrstuvwxyz":
    _W[_c] = 0.50
for _c in "ABCDFGHIJKLMNOPQRSTUVWXYZ":
    _W[_c] = 0.67
for _c in "0123456789":
    _W[_c] = 0.56
_W.update({"I": 0.28, "J": 0.50, "L": 0.56, "M": 0.83, "W": 0.94, "E": 0.67, "T": 0.61})


def text_width(text, size):
    total = 0.0
    for ch in str(text):
        if ord(ch) > 0x2E80:  # CJK and full-width punctuation
            total += 1.0
        else:
            total += _W.get(ch, 0.58)
    return total * size


def wrap_text(text, max_width, size):
    text = str(text).replace("\r", "")
    paragraphs = text.split("\n")
    lines = []
    for para in paragraphs:
        if not para:
            lines.append("")
            continue
        words = para.split(" ")
        cur = ""
        for word in words:
            candidate = word if not cur else cur + " " + word
            if text_width(candidate, size) <= max_width or not cur:
                cur = candidate
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    # Break overlong unspaced tokens (notably Chinese labels) by character.
    fixed = []
    for line in lines:
        if text_width(line, size) <= max_width:
            fixed.append(line)
            continue
        cur = ""
        for ch in line:
            if text_width(cur + ch, size) <= max_width or not cur:
                cur += ch
            else:
                fixed.append(cur)
                cur = ch
        if cur:
            fixed.append(cur)
    return fixed or [""]


def _mix(hex_color, white=0.86):
    h = str(hex_color or "#0072B2").lstrip("#")
    if len(h) != 6:
        return "#F7F9FC"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r = int(r + (255 - r) * white)
    g = int(g + (255 - g) * white)
    b = int(b + (255 - b) * white)
    return "#%02X%02X%02X" % (r, g, b)


def _node_shape(ent, bbox, color, style):
    x, y, w, h = bbox
    shape = ent.get("shape") or ent.get("type") or "protein"
    lw = style.get("line_width", 1.6)
    fill = _mix(color, 0.90) if shape in ("stimulus", "outcome", "small_molecule") else style.get("node_fill", "#F7F9FC")
    stroke = color
    common = 'fill="%s" stroke="%s" stroke-width="%.2f"' % (fill, stroke, lw + 0.6)
    if shape == "stimulus":
        pts = [(x + w * 0.12, y), (x + w * 0.88, y), (x + w, y + h / 2), (x + w * 0.88, y + h), (x + w * 0.12, y + h), (x, y + h / 2)]
        return '<polygon points="%s" %s/>' % (" ".join("%.1f,%.1f" % p for p in pts), common)
    if shape == "outcome":
        pts = [(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)]
        return '<polygon points="%s" %s/>' % (" ".join("%.1f,%.1f" % p for p in pts), common)
    if shape == "cell":
        return '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" %s/>' % (x + w / 2, y + h / 2, w / 2, h / 2, common)
    if shape == "small_molecule":
        return '<circle cx="%.1f" cy="%.1f" r="%.1f" %s/>' % (x + w / 2, y + h / 2, min(w, h) / 2, common)
    if shape == "gene":
        return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" %s/>' % (x, y, w, h, common)
    if shape == "receptor":
        # rounded box with a short transmembrane double line at the left edge
        body = '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" %s/>' % (x, y, w, h, min(10, h / 3), common)
        marks = ('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"/>'
                 '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"/>' %
                 (x + 5, y + h * 0.28, x + 5, y + h * 0.72, stroke, lw,
                  x + 9, y + h * 0.28, x + 9, y + h * 0.72, stroke, lw))
        return body + marks
    return '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" %s/>' % (x, y, w, h, min(12, h / 3), common)


def _text_block(lines, cx, cy, size, color, weight="normal", family="Arial", attrs=""):
    n = len(lines)
    line_h = size * 1.22
    top = cy - (n - 1) * line_h / 2.0 + size * 0.35
    out = ['<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" fill="%s" '
           'text-anchor="middle" font-weight="%s"%s>' % (cx, top, escape(family), size, color, weight, attrs)]
    for i, line in enumerate(lines):
        dy = 0 if i == 0 else line_h
        out.append('<tspan x="%.1f" dy="%.1f">%s</tspan>' % (cx, dy, escape(line)))
    out.append("</text>")
    return "\n".join(out)


def _layer_layout(panel_entities, relations):
    ids = [e["id"] for e in panel_entities]
    idx = {eid: i for i, eid in enumerate(ids)}
    outgoing = {eid: [] for eid in ids}
    indeg = {eid: 0 for eid in ids}
    for rel in relations:
        s, t = rel["source"], rel["target"]
        if s in idx and t in idx and rel["type"] not in ("association", "contains"):
            outgoing[s].append(t)
            indeg[t] += 1
    queue = [eid for eid in ids if indeg[eid] == 0]
    layer = {eid: 0 for eid in ids}
    seen = set()
    while queue:
        cur = queue.pop(0)
        seen.add(cur)
        for nxt in outgoing[cur]:
            layer[nxt] = max(layer[nxt], layer[cur] + 1)
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                queue.append(nxt)
    for eid in ids:
        if eid not in seen:
            layer[eid] = min(layer.get(eid, 0), max(layer.values() or [0]))
    # Place inhibitors/binders/modifiers near their target instead of at the source layer.
    for rel in relations:
        if rel["type"] in ("inhibition", "binding", "modification", "association"):
            s, t = rel["source"], rel["target"]
            if s in layer and t in layer:
                layer[s] = max(layer[s], layer[t] - 1)
    used = sorted(set(layer.values()))
    remap = {v: i for i, v in enumerate(used)}
    return {eid: remap[layer[eid]] for eid in ids}


def _panel_grid(panels, canvas, needs):
    n = len(panels)
    gap = 24
    if n == 1:
        pid = panels[0]["id"]
        nw, nh = needs.get(pid, (420.0, 260.0))
        W = max(float(canvas["width"]), nw + 72.0)
        H = max(float(canvas["height"]), nh + 64.0 + 118.0)
        return ([{"id": pid, "title": panels[0].get("title", ""),
                  "bbox": [36.0, 64.0, W - 72.0, H - 64.0 - 118.0]}], W, H)
    cols = 2 if n <= 4 else 3
    rows = int(math.ceil(n / float(cols)))
    col_need = [0.0] * cols
    row_need = [0.0] * rows
    for i, p in enumerate(panels):
        r, c = divmod(i, cols)
        nw, nh = needs.get(p["id"], (320.0, 220.0))
        col_need[c] = max(col_need[c], nw)
        row_need[r] = max(row_need[r], nh)
    min_w = 72.0 + gap * (cols - 1) + sum(col_need)
    min_h = 64.0 + 118.0 + gap * (rows - 1) + sum(row_need)
    W = max(float(canvas["width"]), min_w)
    H = max(float(canvas["height"]), min_h)
    extra_w = W - 72.0 - gap * (cols - 1) - sum(col_need)
    extra_h = H - 64.0 - 118.0 - gap * (rows - 1) - sum(row_need)
    widths = [col_need[j] + (extra_w * col_need[j] / sum(col_need) if sum(col_need) else extra_w / cols) for j in range(cols)]
    heights = [row_need[i] + (extra_h * row_need[i] / sum(row_need) if sum(row_need) else extra_h / rows) for i in range(rows)]
    xpos, x = [], 36.0
    for w in widths:
        xpos.append(x); x += w + gap
    ypos, y = [], 64.0
    for h in heights:
        ypos.append(y); y += h + gap
    out = []
    for i, p in enumerate(panels):
        r, c = divmod(i, cols)
        out.append({"id": p["id"], "title": p.get("title", ""),
                    "bbox": [xpos[c], ypos[r], widths[c], heights[r]]})
    return out, W, H


def layout(spec):
    canvas = spec["canvas"]
    style = spec["style"]
    entities = spec["entities"]
    relations = spec["relations"]
    panels_raw = spec.get("panels") or [{"id": "A", "title": ""}]
    panel_ids = [p["id"] for p in panels_raw]
    for ent in entities:
        if ent.get("panel") not in panel_ids:
            ent["panel"] = panel_ids[0]

    # Estimate node sizes from wrapped labels.
    for ent in entities:
        size = float(ent.get("font_size") or style["font_size"])
        max_label_w = 190.0
        lines = wrap_text(ent["label"], max_label_w - 26, size)
        tw = max([text_width(l, size) for l in lines] or [0])
        w = max(92.0, min(230.0, tw + 30))
        h = max(46.0, 22 + len(lines) * size * 1.22)
        ent["_w"], ent["_h"] = w, h

    # First pass: how much room does each panel need?
    needs = {}
    layer_cache = {}
    for p in panels_raw:
        pe = [e for e in entities if e["panel"] == p["id"]]
        if not pe:
            needs[p["id"]] = (320.0, 220.0)
            continue
        pe_ids = {e["id"] for e in pe}
        pr = [r for r in relations if r["source"] in pe_ids and r["target"] in pe_ids]
        explicit = all(e.get("x") is not None and e.get("y") is not None for e in pe)
        max_w = max(e["_w"] for e in pe)
        max_h = max(e["_h"] for e in pe)
        if explicit:
            xs = [float(e["x"]) for e in pe]; ys = [float(e["y"]) for e in pe]
            needs[p["id"]] = (max(xs) - min(xs) + max_w + 64.0, max(ys) - min(ys) + max_h + 64.0)
            continue
        layers = _layer_layout(pe, pr)
        layer_cache[p["id"]] = layers
        by_layer = {}
        for e in pe:
            by_layer.setdefault(layers[e["id"]], []).append(e)
        max_cols = max(by_layer.keys()) + 1 if by_layer else 1
        max_rows = max(len(v) for v in by_layer.values()) if by_layer else 1
        gap_x = max(64.0, max_w * 0.45)
        gap_y = max(34.0, max_h * 0.55)
        need_w = max_cols * max_w + (max_cols - 1) * gap_x + 48.0
        need_h = max_rows * max_h + (max_rows - 1) * gap_y + 48.0
        needs[p["id"]] = (need_w, need_h)

    panels, W, H = _panel_grid(panels_raw, canvas, needs)
    canvas["width"], canvas["height"] = int(math.ceil(W)), int(math.ceil(H))

    positions = {}
    for panel in panels:
        pe = [e for e in entities if e["panel"] == panel["id"]]
        if not pe:
            continue
        explicit = all(e.get("x") is not None and e.get("y") is not None for e in pe)
        bx, by, bw, bh = panel["bbox"]
        if explicit:
            for e in pe:
                positions[e["id"]] = (float(e["x"]), float(e["y"]), e["_w"], e["_h"])
            continue
        layers = layer_cache.get(panel["id"]) or _layer_layout(pe, [])
        by_layer = {}
        for e in pe:
            by_layer.setdefault(layers[e["id"]], []).append(e)
        max_w = max(e["_w"] for e in pe)
        max_h = max(e["_h"] for e in pe)
        max_cols = max(by_layer.keys()) + 1 if by_layer else 1
        max_rows = max(len(v) for v in by_layer.values()) if by_layer else 1
        gap_x = max(64.0, max_w * 0.45)
        gap_y = max(34.0, max_h * 0.55)
        total_w = max_cols * max_w + (max_cols - 1) * gap_x
        total_h = max_rows * max_h + (max_rows - 1) * gap_y
        ox = bx + (bw - total_w) / 2.0
        oy = by + (bh - total_h) / 2.0 + 8.0
        for layer_i in range(max_cols):
            col = sorted(by_layer.get(layer_i, []), key=lambda e: e["id"])
            for row_i, e in enumerate(col):
                cx = ox + layer_i * (max_w + gap_x) + max_w / 2.0
                cy = oy + row_i * (max_h + gap_y) + max_h / 2.0
                positions[e["id"]] = (cx, cy, e["_w"], e["_h"])

    bboxes = {eid: (x - w / 2, y - h / 2, w, h) for eid, (x, y, w, h) in positions.items()}
    return panels, positions, bboxes


def _anchor(bbox, toward):
    x, y, w, h = bbox
    cx, cy = x + w / 2, y + h / 2
    tx, ty = toward
    dx, dy = tx - cx, ty - cy
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return cx, cy
    scale = min((w / 2) / abs(dx) if abs(dx) > 1e-9 else 1e9,
                (h / 2) / abs(dy) if abs(dy) > 1e-9 else 1e9)
    return cx + dx * scale, cy + dy * scale


def _curve(p0, p1, bend=16.0):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    cx, cy = mx + nx * bend, my + ny * bend
    # True quadratic midpoint at t=0.5, not the control point.
    mx2, my2 = 0.25 * x0 + 0.5 * cx + 0.25 * x1, 0.25 * y0 + 0.5 * cy + 0.25 * y1
    return "M %.1f %.1f Q %.1f %.1f %.1f %.1f" % (x0, y0, cx, cy, x1, y1), (mx2, my2)


def _edge_style(rel, style):
    t = rel["type"]
    if t == "activation": return "#0072B2", "solid", 2.0, "arrow"
    if t == "inhibition": return "#D55E00", "solid", 2.2, "bar"
    if t == "binding": return "#009E73", "solid", 1.8, "dot"
    if t == "contains": return "#7F7F7F", "dashed", 1.4, "none"
    if t == "sequence": return "#CC79A7", "solid", 1.8, "arrow"
    if t == "transport": return "#56B4E9", "dashed", 1.8, "arrow"
    if t == "modification": return "#E69F00", "solid", 1.8, "arrow"
    if t == "association": return "#7F7F7F", "solid", 1.4, "none"
    return "#999999", "dotted", 1.4, "arrow"


def render_svg(spec):
    style = spec["style"]
    canvas = spec["canvas"]
    family = style["font_family"]
    panels, positions, bboxes = layout(spec)
    W, H = canvas["width"], canvas["height"]
    out = []
    out.append('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
               'role="img" aria-label="%s">' % (W, H, W, H, escape(spec.get("title") or spec.get("case_id") or "scientific schematic")))
    out.append("<defs>")
    out.append('<marker id="arrow-blue" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#0072B2"/></marker>')
    out.append('<marker id="arrow-pink" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#CC79A7"/></marker>')
    out.append('<marker id="arrow-cyan" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#56B4E9"/></marker>')
    out.append('<marker id="arrow-orange" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#E69F00"/></marker>')
    out.append('<marker id="arrow-gray" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#7F7F7F"/></marker>')
    out.append("</defs>")
    out.append('<rect id="background" x="0" y="0" width="%d" height="%d" fill="%s"/>' % (W, H, canvas.get("background", "#FFFFFF")))
    if spec.get("title"):
        out.append(_text_block([spec["title"]], W / 2.0, 34, style.get("title_size", 18), style.get("text_color", "#111111"), "bold", family))

    # Panels and groups
    out.append('<g id="layer-panels">')
    for p in panels:
        bx, by, bw, bh = p["bbox"]
        out.append('<g id="panel-%s" data-panel-id="%s">' % (escape(str(p["id"])), escape(str(p["id"]))))
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="10" fill="#FFFFFF" stroke="#D9DEE7" stroke-width="1"/>'
                   % (bx, by, bw, bh))
        out.append(_text_block([str(p["id"])], bx + 18, by + 20, style.get("panel_label_size", 20), "#333333", "bold", family))
        if p.get("title"):
            out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="12" fill="%s">%s</text>'
                       % (bx + 38, by + 20, escape(family), style.get("muted", "#666666"), escape(p["title"])))
        out.append("</g>")
    out.append("</g>")

    out.append('<g id="layer-groups">')
    for grp in spec.get("groups", []):
        members = [m for m in grp.get("members", []) if m in bboxes]
        if not members:
            continue
        xs0 = min(bboxes[m][0] for m in members); ys0 = min(bboxes[m][1] for m in members)
        xs1 = max(bboxes[m][0] + bboxes[m][2] for m in members); ys1 = max(bboxes[m][1] + bboxes[m][3] for m in members)
        pad = 18
        out.append('<g id="group-%s" data-group-id="%s">' % (escape(grp["id"]), escape(grp["id"])))
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="14" fill="none" stroke="#9AA4B2" '
                   'stroke-width="1.2" stroke-dasharray="6 4"/>' % (xs0 - pad, ys0 - pad, xs1 - xs0 + 2 * pad, ys1 - ys0 + 2 * pad))
        out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="11" fill="#5B6573">%s</text>'
                   % (xs0 - pad + 8, ys0 - pad + 14, escape(family), escape(grp["label"])))
        out.append("</g>")
    out.append("</g>")

    # Edges first, so nodes sit above them.
    out.append('<g id="layer-edges">')
    edge_meta = []
    for rel in spec["relations"]:
        if rel["source"] not in bboxes or rel["target"] not in bboxes:
            continue
        sb, tb = bboxes[rel["source"]], bboxes[rel["target"]]
        sc = (sb[0] + sb[2] / 2, sb[1] + sb[3] / 2)
        tc = (tb[0] + tb[2] / 2, tb[1] + tb[3] / 2)
        p0 = _anchor(sb, tc); p1 = _anchor(tb, sc)
        color, dash, width, end = _edge_style(rel, style)
        if rel["type"] == "inhibition":
            # Stop short of the target and draw a perpendicular bar.
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            ln = math.hypot(dx, dy) or 1.0
            ux, uy = dx / ln, dy / ln
            p1s = (p1[0] - ux * 10, p1[1] - uy * 10)
            d, mid = _curve(p0, p1s, 10)
            out.append('<g id="relation-%s" data-relation-id="%s" data-evidence="%s">' %
                       (escape(rel["id"]), escape(rel["id"]), escape(",".join(rel.get("evidence", [])))))
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-dasharray="%s"/>' %
                       (d, color, width, dash if dash != "solid" else "none"))
            bx, by = p1s
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.2f"/>' %
                       (bx - uy * 8, by + ux * 8, bx + uy * 8, by - ux * 8, color, width + 1.2))
            out.append("</g>")
        else:
            d, mid = _curve(p0, p1, 16 if rel["type"] in ("activation", "inhibition") else 8)
            marker = ""
            if end == "arrow":
                marker = ' marker-end="url(#%s)"' % {"#0072B2": "arrow-blue", "#CC79A7": "arrow-pink", "#56B4E9": "arrow-cyan", "#E69F00": "arrow-orange"}.get(color, "arrow-gray")
            out.append('<g id="relation-%s" data-relation-id="%s" data-evidence="%s">' %
                       (escape(rel["id"]), escape(rel["id"]), escape(",".join(rel.get("evidence", [])))))
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-dasharray="%s"%s/>' %
                       (d, color, width, {"solid": "none", "dashed": "6 4", "dotted": "2 3"}.get(dash, "none"), marker))
            if end == "dot":
                out.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" stroke="#FFFFFF" stroke-width="1"/>' % (p1[0], p1[1], color))
            out.append("</g>")
        if rel.get("label"):
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            ln = math.hypot(dx, dy) or 1.0
            lx, ly = mid[0] - dy / ln * 13.0, mid[1] + dx / ln * 13.0
            label = str(rel["label"])
            tw = text_width(label, 10.5)
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="14" rx="3" fill="#FFFFFF" fill-opacity="0.94"/>'
                       % (lx - tw / 2 - 3, ly - 11, tw + 6))
            out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="10.5" fill="%s" text-anchor="middle">%s</text>'
                       % (lx, ly, escape(family), style.get("muted", "#666666"), escape(label)))
        edge_meta.append({"id": rel["id"], "source": rel["source"], "target": rel["target"], "type": rel["type"], "path": d})
    out.append("</g>")

    # Nodes
    out.append('<g id="layer-nodes">')
    node_meta = []
    for ent in spec["entities"]:
        if ent["id"] not in bboxes:
            continue
        x, y, w, h = bboxes[ent["id"]]
        color = ent.get("color") or "#0072B2"
        out.append('<g id="entity-%s" data-entity-id="%s" data-entity-type="%s" data-evidence="%s">' %
                   (escape(ent["id"]), escape(ent["id"]), escape(ent["type"]), escape(",".join(ent.get("evidence", [])))))
        out.append(_node_shape(ent, (x, y, w, h), color, style))
        size = float(ent.get("font_size") or style["font_size"])
        lines = wrap_text(ent["label"], w - 24, size)
        out.append(_text_block(lines, x + w / 2, y + h / 2, size, style.get("text_color", "#111111"), "normal", family))
        out.append("</g>")
        node_meta.append({"id": ent["id"], "label": ent["label"], "type": ent["type"], "bbox": [x, y, w, h], "color": color})
    out.append("</g>")

    # Data panels
    out.append('<g id="layer-data">')
    chart_meta = []
    placeholder_panels = []
    for p in panels:
        has = any(d.get("panel") == p["id"] for d in spec.get("data", []))
        if not has:
            placeholder_panels.append(p)
    data_by_panel = {}
    for d in spec.get("data", []):
        data_by_panel.setdefault(d.get("panel"), []).append(d)
    for pid, items in data_by_panel.items():
        panel = next((p for p in panels if p["id"] == pid), panels[0])
        bx, by, bw, bh = panel["bbox"]
        n = len(items)
        for i, d in enumerate(items):
            cell_h = bh / max(1, n)
            bbox = (bx + 20, by + 30 + i * cell_h, bw - 40, cell_h - 36)
            svg, meta = render_chart(d, bbox, style)
            if svg:
                out.append(svg)
                chart_meta.append(meta)
    out.append("</g>")

    # Scale bars and free annotations
    out.append('<g id="layer-annotations">')
    for i, sb in enumerate(spec.get("scale_bars", []), 1):
        panel = next((p for p in panels if p["id"] == sb.get("panel")), panels[0])
        bx, by, bw, bh = panel["bbox"]
        x = float(sb.get("x") if sb.get("x") is not None else bx + 40)
        y = float(sb.get("y") if sb.get("y") is not None else by + bh - 40)
        length = float(sb.get("pixel_length") or 70)
        out.append('<g class="scale-bar" id="scale-bar-%d" data-scale-bar-id="%s">' % (i, escape(str(sb.get("id", i)))))
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#111111" stroke-width="2.4"/>' % (x, y, x + length, y))
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#111111" stroke-width="2.4"/>' % (x, y - 5, x, y + 5))
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#111111" stroke-width="2.4"/>' % (x + length, y - 5, x + length, y + 5))
        out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="11" fill="#111111" text-anchor="middle">%s</text>' % (x + length / 2, y + 17, escape(family), escape(str(sb.get("label")))))
        out.append("</g>")
    out.append("</g>")

    # Legend
    legend_items = []
    for typ in sorted({e["type"] for e in spec["entities"]}):
        color = next((e.get("color") for e in spec["entities"] if e["type"] == typ), "#0072B2")
        label = (spec.get("legend_labels") or {}).get(typ, typ.replace("_", " "))
        legend_items.append((label, color, "box"))
    for typ in sorted({r["type"] for r in spec["relations"]}):
        color, dash, width, end = _edge_style({"type": typ}, style)
        label = (spec.get("legend_labels") or {}).get(typ, typ)
        legend_items.append((label, color, "line-" + end))
    out.append('<g id="layer-legend">')
    if legend_items:
        cols = 4 if len(legend_items) > 6 else 2
        rows = int(math.ceil(len(legend_items) / float(cols)))
        lx0, ly0 = 40.0, H - 100.0
        for i, (label, color, kind) in enumerate(legend_items):
            r, c = divmod(i, cols)
            x = lx0 + c * (W - 80) / cols
            y = ly0 + r * 22
            if kind == "box":
                out.append('<rect x="%.1f" y="%.1f" width="12" height="12" fill="%s" stroke="#333333" stroke-width="0.6"/>' % (x, y - 9, color))
            else:
                out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (x, y - 3, x + 18, y - 3, color))
                if kind == "line-bar":
                    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (x + 18, y - 8, x + 18, y + 2, color))
                elif kind == "line-dot":
                    out.append('<circle cx="%.1f" cy="%.1f" r="3.5" fill="%s"/>' % (x + 18, y - 3, color))
            out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="10.5" fill="%s">%s</text>' % (x + 24, y, escape(family), style.get("text_color", "#111111"), escape(str(label))))
    out.append("</g>")
    out.append('<text x="40" y="%d" font-family="%s" font-size="9" fill="#7A8494">Source: see evidence.json; generated from the supplied materials; no values were added.</text>' % (H - 8, escape(family)))
    out.append("</svg>")
    meta = {
        "canvas": {"width": W, "height": H},
        "panels": [{"id": p["id"], "bbox": p["bbox"]} for p in panels],
        "nodes": node_meta,
        "edges": edge_meta,
        "charts": chart_meta,
        "legend": [{"label": l, "color": c, "kind": k} for l, c, k in legend_items],
    }
    return "\n".join(out), meta
