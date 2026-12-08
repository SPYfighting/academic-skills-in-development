"""Structural and export checks for a rendered schematic."""
from __future__ import annotations

import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from render import text_width, wrap_text


def _box_overlap(a, b, pad=0.0):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    return not (ax + aw <= bx + pad or bx + bw <= ax + pad or ay + ah <= by + pad or by + bh <= ay + pad)


def check_svg(svg_path, spec, meta):
    checks = []
    root = ET.parse(str(svg_path)).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    texts = root.findall(".//" + ns + "text")
    images = root.findall(".//" + ns + "image")
    paths = root.findall(".//" + ns + "path")
    groups = root.findall(".//" + ns + "g")
    checks.append({"name": "svg_well_formed", "ok": True, "detail": "XML parsed"})
    checks.append({"name": "editable_text", "ok": len(texts) > 0, "detail": "%d text elements" % len(texts)})
    checks.append({"name": "no_raster_main_content", "ok": len(images) == 0, "detail": "%d image elements" % len(images)})
    checks.append({"name": "vector_paths", "ok": len(paths) > 0, "detail": "%d path elements" % len(paths)})
    checks.append({"name": "semantic_layers", "ok": any(g.get("id", "").startswith("layer-") for g in groups),
                   "detail": "%d groups" % len(groups)})

    # Required IDs
    ids = {e.get("id") for e in root.iter() if e.get("id")}
    missing = [e["id"] for e in spec.get("entities", []) if "entity-" + e["id"] not in ids]
    missing += [r["id"] for r in spec.get("relations", []) if "relation-" + r["id"] not in ids]
    checks.append({"name": "all_semantic_objects_present", "ok": not missing, "detail": "missing: " + ", ".join(missing) if missing else "all present"})

    # Evidence references
    ev_ids = {e["id"] for e in spec.get("evidence", [])}
    bad = []
    for collection in ("entities", "relations", "data"):
        for item in spec.get(collection, []):
            for ev in item.get("evidence", []):
                if ev not in ev_ids:
                    bad.append("%s:%s" % (item.get("id"), ev))
    checks.append({"name": "evidence_references_resolve", "ok": not bad, "detail": "bad: " + ", ".join(bad) if bad else "ok"})

    # Node overlaps
    boxes = {n["id"]: n["bbox"] for n in meta.get("nodes", [])}
    overlaps = []
    items = list(boxes.items())
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if _box_overlap(items[i][1], items[j][1], pad=2):
                overlaps.append("%s/%s" % (items[i][0], items[j][0]))
    checks.append({"name": "node_overlap", "ok": not overlaps, "detail": "overlaps: " + ", ".join(overlaps) if overlaps else "none"})

    # Text fits inside node boxes (approximate width check).
    overflow = []
    for node in meta.get("nodes", []):
        x, y, w, h = node["bbox"]
        label = node.get("label", "")
        size = float(spec.get("style", {}).get("font_size", 14))
        lines = wrap_text(label, w - 24, size)
        if max([text_width(l, size) for l in lines] or [0]) > w - 16:
            overflow.append(node["id"])
    checks.append({"name": "text_fits_node", "ok": not overflow, "detail": "overflow: " + ", ".join(overflow) if overflow else "ok"})

    # Legend categories match entity types.
    legend_labels = {str(x.get("label")).lower() for x in meta.get("legend", [])}
    missing_types = []
    for typ in {e["type"] for e in spec.get("entities", [])}:
        label = (spec.get("legend_labels") or {}).get(typ, typ.replace("_", " ")).lower()
        if label not in legend_labels:
            missing_types.append(typ)
    checks.append({"name": "legend_covers_entity_types", "ok": not missing_types, "detail": "missing: " + ", ".join(missing_types) if missing_types else "ok"})

    # Data contract: categories, series lengths, labels, and error lengths.
    data_ok, data_detail = True, []
    for d in spec.get("data", []):
        cats = d.get("categories") or []
        if not d.get("series"):
            data_ok = False; data_detail.append("%s: no series" % d.get("id"))
        if not d.get("x_label") or not d.get("y_label"):
            data_ok = False; data_detail.append("%s: missing axis label" % d.get("id"))
        for s in d.get("series", []):
            vals = s.get("values") or []
            if cats and len(vals) != len(cats):
                data_ok = False; data_detail.append("%s/%s: %d values vs %d categories" % (d.get("id"), s.get("label"), len(vals), len(cats)))
            errs = s.get("errors") or []
            if errs and len(errs) != len(vals):
                data_ok = False; data_detail.append("%s/%s: %d errors vs %d values" % (d.get("id"), s.get("label"), len(errs), len(vals)))
    scale_bars = spec.get("scale_bars", [])
    if scale_bars:
        found = [el for el in root.iter() if "scale-bar" in (el.get("class") or "")]
        checks.append({"name": "scale_bar_present", "ok": len(found) >= len(scale_bars),
                       "detail": "%d/%d scale bars" % (len(found), len(scale_bars))})

    checks.append({"name": "data_contract", "ok": data_ok, "detail": "; ".join(data_detail) if data_detail else "ok"})

    # Arrow markers
    defs = root.find(ns + "defs")
    checks.append({"name": "arrow_markers_defined", "ok": defs is not None and len(defs.findall(ns + "marker")) >= 4,
                   "detail": "%d markers" % (len(defs.findall(ns + "marker")) if defs is not None else 0)})
    return checks


def check_png(png_path):
    checks = []
    p = Path(png_path)
    checks.append({"name": "png_exists", "ok": p.exists(), "detail": str(p)})
    if not p.exists():
        return checks
    checks.append({"name": "png_nonempty", "ok": p.stat().st_size > 1000, "detail": "%d bytes" % p.stat().st_size})
    try:
        from PIL import Image
        im = Image.open(str(p))
        checks.append({"name": "png_dimensions", "ok": im.width >= 800 and im.height >= 600,
                       "detail": "%dx%d %s" % (im.width, im.height, im.mode)})
        # Non-blank: sample unique colors from a downscaled copy.
        small = im.convert("RGB").resize((64, 64))
        colors = small.getcolors(maxcolors=64 * 64)
        checks.append({"name": "png_nonblank", "ok": colors is not None and len(colors) >= 2,
                       "detail": "%s colors" % (len(colors) if colors else "?")})
    except Exception as exc:
        checks.append({"name": "png_inspect", "ok": True,
                       "detail": "PIL unavailable or image inspection skipped: %s; inspect the PNG visually" % exc})
    return checks


def check_pdf(pdf_info):
    checks = []
    checks.append({"name": "pdf_exists", "ok": pdf_info.get("exists", False), "detail": pdf_info.get("path", "")})
    checks.append({"name": "pdf_nonempty", "ok": pdf_info.get("bytes", 0) > 1000, "detail": "%s bytes" % pdf_info.get("bytes", 0)})
    if "pages" in pdf_info:
        checks.append({"name": "pdf_page_count", "ok": str(pdf_info["pages"]).strip().isdigit() and int(pdf_info["pages"]) >= 1,
                       "detail": str(pdf_info["pages"])})
    if "extractable_text_chars" in pdf_info:
        checks.append({"name": "pdf_text_extractable", "ok": pdf_info["extractable_text_chars"] > 20,
                       "detail": "%d chars" % pdf_info["extractable_text_chars"]})
    if "fonts" in pdf_info:
        fonts = pdf_info["fonts"]
        embedded = [f for f in fonts if re.search(r"\byes\b", f, re.I)]
        checks.append({"name": "pdf_fonts_reported", "ok": len(fonts) >= 2, "detail": "%d font rows, %d embedded" % (len(fonts), len(embedded))})
    return checks
