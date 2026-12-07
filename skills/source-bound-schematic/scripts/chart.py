"""Small dependency-free SVG chart renderer.

Only values present in the source data are plotted. Missing values become gaps;
nothing is interpolated or invented.
"""
from __future__ import annotations

import math
from xml.sax.saxutils import escape

from model import nice_ticks


def _num(value):
    if value is None or value == "":
        return None
    try:
        cleaned = str(value).strip().replace(",", "").replace("%", "")
        return float(cleaned)
    except (TypeError, ValueError):
        return None


def _fmt(value):
    if value is None:
        return ""
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return ("%.3g" % value)


def _text(x, y, s, size=11, anchor="middle", fill="#111111", weight="normal", family="Arial"):
    return ('<text x="%.1f" y="%.1f" font-family="%s" font-size="%s" fill="%s" '
            'text-anchor="%s" font-weight="%s">%s</text>' %
            (x, y, escape(family), size, fill, anchor, weight, escape(str(s))))


def render_chart(data, bbox, style):
    """Return an SVG group string for one chart.

    data keys: chart (bar|grouped_bar|line|scatter), title, x_label, y_label,
    categories, series[{label, values, color?}], y_min, y_max, evidence.
    """
    x0, y0, w, h = [float(v) for v in bbox]
    family = style.get("font_family", "Arial")
    text_color = style.get("text_color", "#111111")
    muted = style.get("muted", "#666666")
    grid = "#E3E7ED"
    axis = "#333333"
    palette = style.get("palette", ["#0072B2", "#D55E00", "#009E73", "#CC79A7"])
    chart = str(data.get("chart") or data.get("type") or "bar").lower()
    if chart in ("grouped-bar", "grouped bar"):
        chart = "grouped_bar"

    title = str(data.get("title") or "")
    cats = [str(c) for c in (data.get("categories") or [])]
    series = []
    for i, s in enumerate(data.get("series") or []):
        if not isinstance(s, dict):
            s = {"label": "series %d" % (i + 1), "values": s}
        vals = [_num(v) for v in (s.get("values") or [])]
        raw_err = s.get("errors", s.get("yerr", s.get("error")))
        if isinstance(raw_err, (int, float)):
            errs = [float(raw_err)] * len(vals)
        elif isinstance(raw_err, list):
            errs = [_num(x) for x in raw_err]
        else:
            errs = [None] * len(vals)
        series.append({
            "label": str(s.get("label") or "series %d" % (i + 1)),
            "values": vals,
            "errors": errs,
            "color": s.get("color") or palette[i % len(palette)],
        })
    if not series:
        return "", {"error": "no series"}

    left, right, top, bottom = 62.0, 22.0, 44.0, 54.0
    px0, py0 = x0 + left, y0 + top
    pw, ph = max(40.0, w - left - right), max(40.0, h - top - bottom)
    px1, py1 = px0 + pw, py0 + ph

    all_vals = [v for s in series for v in s["values"] if v is not None]
    if chart == "bar" or chart == "grouped_bar":
        lo = min(0.0, min(all_vals) if all_vals else 0.0)
        hi = max(0.0, max(all_vals) if all_vals else 1.0)
    else:
        lo = min(all_vals) if all_vals else 0.0
        hi = max(all_vals) if all_vals else 1.0
        pad = (hi - lo) * 0.08 or 1.0
        lo -= pad
        hi += pad
    if data.get("y_min") is not None:
        lo = float(data["y_min"])
    if data.get("y_max") is not None:
        hi = float(data["y_max"])
    if hi == lo:
        hi = lo + 1.0
    ticks = nice_ticks(lo, hi, 5)
    lo, hi = ticks[0], ticks[-1]
    span = hi - lo

    def sy(v):
        return py1 - (v - lo) / span * ph

    out = ['<g class="data-panel" data-data-id="%s">' % escape(str(data.get("id", "")))]
    if title:
        out.append(_text(x0 + w / 2.0, y0 + 22, title, 13, "middle", text_color, "bold", family))
    # Grid and y ticks
    for t in ticks:
        yy = sy(t)
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.8"/>'
                   % (px0, yy, px1, yy, grid))
        out.append(_text(px0 - 8, yy + 3.5, _fmt(t), 10, "end", muted, "normal", family))
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.1"/>'
               % (px0, py0, px0, py1, axis))
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.1"/>'
               % (px0, py1, px1, py1, axis))
    if data.get("y_label"):
        out.append('<text transform="translate(%.1f %.1f) rotate(-90)" font-family="%s" '
                   'font-size="11" fill="%s" text-anchor="middle">%s</text>'
                   % (x0 + 14, y0 + top + ph / 2.0, escape(family), text_color, escape(str(data["y_label"]))))
    if data.get("x_label"):
        out.append(_text(x0 + w / 2.0, y0 + h - 10, str(data["x_label"]), 11, "middle", text_color, "normal", family))

    n = max(1, len(cats) or max(len(s["values"]) for s in series))
    if chart in ("bar", "grouped_bar"):
        slot = pw / n
        if chart == "bar" and len(series) > 1:
            chart = "grouped_bar"
        if chart == "bar":
            bw = slot * 0.62
            for i, s in enumerate(series):
                v = s["values"][i] if i < len(s["values"]) else None
                if v is None:
                    continue
                cx = px0 + slot * (i + 0.5)
                top_y = sy(max(0.0, v)); bot_y = sy(min(0.0, v))
                out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" '
                           'stroke="#222222" stroke-width="0.6"/>' % (cx - bw / 2, top_y, bw, max(0.6, bot_y - top_y), s["color"]))
        else:
            gw = slot * 0.78
            bw = gw / max(1, len(series))
            for si, s in enumerate(series):
                for i, v in enumerate(s["values"]):
                    if v is None or i >= n:
                        continue
                    cx = px0 + slot * (i + 0.5) - gw / 2 + bw * (si + 0.5)
                    top_y = sy(max(0.0, v)); bot_y = sy(min(0.0, v))
                    out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" '
                               'stroke="#222222" stroke-width="0.6"/>' % (cx - bw * 0.44, top_y, bw * 0.88, max(0.6, bot_y - top_y), s["color"]))
    elif chart == "line":
        if n > 1:
            xs = [px0 + pw * (i + 0.5) / n for i in range(n)]
        else:
            xs = [px0 + pw / 2.0]
        for s in series:
            pts = []
            for i, v in enumerate(s["values"]):
                if v is None or i >= n:
                    continue
                pts.append((xs[i], sy(v)))
            if len(pts) >= 2:
                d = "M " + " L ".join("%.1f %.1f" % p for p in pts)
                out.append('<path d="%s" fill="none" stroke="%s" stroke-width="2"/>' % (d, s["color"]))
            for x, y in pts:
                out.append('<circle cx="%.1f" cy="%.1f" r="3.2" fill="%s" stroke="#FFFFFF" stroke-width="0.8"/>' % (x, y, s["color"]))
    else:  # scatter
        xs = [px0 + pw * (i + 0.5) / n for i in range(n)]
        for s in series:
            for i, v in enumerate(s["values"]):
                if v is None or i >= n:
                    continue
                out.append('<circle cx="%.1f" cy="%.1f" r="4" fill="%s" fill-opacity="0.85" '
                           'stroke="#222222" stroke-width="0.6"/>' % (xs[i], sy(v), s["color"]))

    # Error bars (symmetric). Missing or non-numeric errors are skipped.
    for si, s in enumerate(series):
        for i, v in enumerate(s["values"]):
            if v is None or i >= n:
                continue
            e = s["errors"][i] if i < len(s["errors"]) else None
            if e is None or e <= 0:
                continue
            if chart == "bar":
                cx = px0 + pw * (i + 0.5) / n
            elif chart == "grouped_bar":
                slot = pw / n
                gw = slot * 0.78
                bw = gw / max(1, len(series))
                cx = px0 + slot * (i + 0.5) - gw / 2 + bw * (si + 0.5)
            else:
                cx = px0 + pw * (i + 0.5) / n
            y_hi, y_lo = sy(v + e), sy(v - e)
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#222222" stroke-width="1.1"/>' % (cx, y_hi, cx, y_lo))
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#222222" stroke-width="1.1"/>' % (cx - 4, y_hi, cx + 4, y_hi))
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#222222" stroke-width="1.1"/>' % (cx - 4, y_lo, cx + 4, y_lo))

    # X tick labels
    for i, c in enumerate(cats[:n]):
        cx = px0 + pw * (i + 0.5) / n
        label = c if len(c) <= 12 else c[:11] + "…"
        out.append(_text(cx, py1 + 16, label, 10, "middle", text_color, "normal", family))
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cx, py1, cx, py1 + 4, axis))

    # Legend
    if len(series) > 1:
        lx = px0
        ly = y0 + 36
        for s in series:
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="3"/>' % (lx, ly, lx + 16, ly, s["color"]))
            out.append(_text(lx + 21, ly + 3.5, s["label"], 10, "start", text_color, "normal", family))
            lx += 28 + 6.2 * len(s["label"])
    out.append("</g>")
    meta = {"id": data.get("id"), "chart": chart, "series": len(series), "categories": len(cats), "ticks": ticks}
    return "\n".join(out), meta
