"""Specification model and validation for source-bound scientific schematics.

The spec is deliberately plain JSON so an agent can build it from case.json,
task.md, tables, and figure sources without importing this module.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

OKABE_ITO = [
    "#0072B2", "#D55E00", "#009E73", "#CC79A7",
    "#E69F00", "#56B4E9", "#F0E442", "#000000", "#7F7F7F",
]

TYPE_ALIASES = {
    "stimulus": "stimulus", "ligand": "stimulus", "input": "stimulus",
    "receptor": "receptor", "channel": "receptor",
    "protein": "protein", "enzyme": "protein", "kinase": "protein",
    "gene": "gene", "transcript": "gene", "mrna": "gene",
    "cell": "cell", "cell_type": "cell", "organelle": "cell",
    "compartment": "compartment", "pathway": "compartment",
    "outcome": "outcome", "phenotype": "outcome", "readout": "outcome",
    "process": "process", "step": "process", "state": "process",
    "small_molecule": "small_molecule", "metabolite": "small_molecule", "drug": "small_molecule",
}

RELATION_TYPES = {
    "activation", "inhibition", "binding", "contains", "sequence",
    "transport", "modification", "association", "unknown",
}

RELATION_LABELS = {
    "activation": "activates",
    "inhibition": "inhibits",
    "binding": "binds",
    "contains": "contains",
    "sequence": "then",
    "transport": "transports",
    "modification": "modifies",
    "association": "associates with",
    "unknown": "relation",
}

DEFAULT_CANVAS = {"width": 1200, "height": 800, "background": "#FFFFFF"}
DEFAULT_STYLE = {
    "font_family": "Arial, Helvetica, sans-serif",
    "font_size": 14,
    "title_size": 18,
    "panel_label_size": 20,
    "line_width": 1.6,
    "node_fill": "#F7F9FC",
    "node_stroke": "#2B2B2B",
    "text_color": "#111111",
    "muted": "#666666",
    "palette": OKABE_ITO,
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _norm_type(value):
    key = str(value or "").strip().lower().replace(" ", "_").replace("-", "_")
    return TYPE_ALIASES.get(key, "protein")


def _norm_relation(value):
    key = str(value or "").strip().lower().replace(" ", "_").replace("-", "_")
    aliases = {
        "activate": "activation", "activates": "activation", "positive": "activation",
        "inhibit": "inhibition", "inhibits": "inhibition", "repression": "inhibition",
        "suppression": "inhibition", "negative": "inhibition",
        "bind": "binding", "interaction": "binding", "interacts": "binding",
        "include": "contains", "part_of": "contains", "member_of": "contains",
        "next": "sequence", "flow": "sequence", "order": "sequence",
        "translocate": "transport", "transport": "transport",
        "phosphorylate": "modification", "modify": "modification",
        "associate": "association",
    }
    key = aliases.get(key, key)
    return key if key in RELATION_TYPES else "unknown"


def normalize_spec(raw, base_dir=None):
    """Return a stable spec with defaults, aliases resolved, and colors assigned."""
    if not isinstance(raw, dict):
        raise ValueError("spec must be a JSON object")
    base_dir = Path(base_dir or ".")
    spec = dict(raw)
    spec.setdefault("case_id", raw.get("caseId") or raw.get("id") or "case")
    spec.setdefault("title", raw.get("name") or "")
    spec.setdefault("task_type", raw.get("workorder") or raw.get("type") or "editable_relationship_schematic")

    canvas = dict(DEFAULT_CANVAS)
    canvas.update(raw.get("canvas") or {})
    for key in ("width", "height"):
        canvas[key] = int(canvas[key])
    spec["canvas"] = canvas

    style = dict(DEFAULT_STYLE)
    style.update(raw.get("style") or {})
    labels = " ".join(str(e.get("label", "")) for e in _as_list(raw.get("entities")) if isinstance(e, dict))
    if any(ord(ch) > 0x2E80 for ch in labels) and str(style.get("font_family", "")).startswith("Arial"):
        import platform
        style["font_family"] = ("Arial Unicode MS, PingFang SC, Arial, sans-serif" if platform.system() == "Darwin"
                                else "Noto Sans CJK SC, Source Han Sans SC, DejaVu Sans, sans-serif")
    if not isinstance(style.get("palette"), list) or not style["palette"]:
        style["palette"] = OKABE_ITO
    spec["style"] = style

    evidence = []
    for i, item in enumerate(_as_list(raw.get("evidence"))):
        if isinstance(item, str):
            item = {"id": "EV%d" % (i + 1), "quote": item}
        item = dict(item)
        item.setdefault("id", "EV%d" % (i + 1))
        item.setdefault("source", "")
        item.setdefault("locator", "")
        item.setdefault("quote", "")
        evidence.append(item)
    spec["evidence"] = evidence

    panels = []
    for i, item in enumerate(_as_list(raw.get("panels"))):
        item = dict(item) if isinstance(item, dict) else {"id": str(item)}
        item.setdefault("id", chr(65 + i))
        item.setdefault("title", "")
        item.setdefault("bbox", None)
        panels.append(item)
    spec["panels"] = panels

    groups = []
    for i, item in enumerate(_as_list(raw.get("groups"))):
        item = dict(item) if isinstance(item, dict) else {"id": str(item)}
        item.setdefault("id", "G%d" % (i + 1))
        item.setdefault("label", item["id"])
        item.setdefault("members", [])
        item.setdefault("panel", "")
        item.setdefault("style", "compartment")
        groups.append(item)
    spec["groups"] = groups

    entities = []
    seen = set()
    for i, item in enumerate(_as_list(raw.get("entities"))):
        item = dict(item) if isinstance(item, dict) else {"label": str(item)}
        eid = str(item.get("id") or "E%d" % (i + 1))
        if eid in seen:
            raise ValueError("duplicate entity id: %s" % eid)
        seen.add(eid)
        item["id"] = eid
        item["label"] = str(item.get("label") or eid)
        item["type"] = _norm_type(item.get("type"))
        item.setdefault("panel", panels[0]["id"] if panels else "A")
        item.setdefault("evidence", [])
        item.setdefault("x", None)
        item.setdefault("y", None)
        item.setdefault("shape", None)
        entities.append(item)
    spec["entities"] = entities

    relations = []
    for i, item in enumerate(_as_list(raw.get("relations"))):
        item = dict(item) if isinstance(item, dict) else {}
        rid = str(item.get("id") or "R%d" % (i + 1))
        item["id"] = rid
        item["source"] = str(item.get("source") or item.get("from") or "")
        item["target"] = str(item.get("target") or item.get("to") or "")
        item["type"] = _norm_relation(item.get("type") or item.get("relation"))
        item.setdefault("label", RELATION_LABELS.get(item["type"], ""))
        item.setdefault("evidence", [])
        item.setdefault("direction", "forward")
        relations.append(item)
    spec["relations"] = relations

    data = []
    for i, item in enumerate(_as_list(raw.get("data") or raw.get("charts"))):
        item = dict(item) if isinstance(item, dict) else {}
        item.setdefault("id", "D%d" % (i + 1))
        item.setdefault("chart", item.get("type") or "bar")
        item.setdefault("panel", panels[-1]["id"] if panels else "B")
        item.setdefault("title", "")
        item.setdefault("x_label", "")
        item.setdefault("y_label", "")
        item.setdefault("categories", [])
        item.setdefault("series", [])
        item.setdefault("evidence", [])
        data.append(item)
    spec["data"] = data

    scale_bars = []
    for i, item in enumerate(_as_list(raw.get("scale_bars") or raw.get("scaleBars"))):
        item = dict(item) if isinstance(item, dict) else {}
        item.setdefault("id", "SB%d" % (i + 1))
        item.setdefault("panel", panels[0]["id"] if panels else "A")
        item.setdefault("length", 10)
        item.setdefault("unit", "μm")
        item.setdefault("label", "%s %s" % (item["length"], item["unit"]))
        item.setdefault("pixel_length", 70)
        item.setdefault("x", None)
        item.setdefault("y", None)
        scale_bars.append(item)
    spec["scale_bars"] = scale_bars

    # Assign a stable color per entity type unless the entity already has one.
    type_order = []
    for ent in entities:
        if ent["type"] not in type_order:
            type_order.append(ent["type"])
    type_colors = {}
    for idx, typ in enumerate(type_order):
        type_colors[typ] = style["palette"][idx % len(style["palette"])]
    for ent in entities:
        if not ent.get("color"):
            ent["color"] = type_colors[ent["type"]]
    spec["type_colors"] = type_colors

    # Normalize evidence references to strings.
    for collection in ("entities", "relations", "data"):
        for item in spec[collection]:
            item["evidence"] = [str(x) for x in _as_list(item.get("evidence"))]

    spec["_base_dir"] = str(base_dir)
    return spec


def validate_spec(spec):
    """Return (errors, warnings). Errors block rendering; warnings do not."""
    errors, warnings = [], []
    ents = {e["id"]: e for e in spec.get("entities", [])}
    if not ents and not spec.get("data"):
        errors.append("no entities or data defined")
    elif not ents:
        warnings.append("data-only figure: no mechanism entities")
    for rel in spec.get("relations", []):
        if rel["source"] not in ents:
            errors.append("relation %s has unknown source %s" % (rel["id"], rel["source"]))
        if rel["target"] not in ents:
            errors.append("relation %s has unknown target %s" % (rel["id"], rel["target"]))
        if rel["source"] == rel["target"]:
            warnings.append("relation %s is a self-loop" % rel["id"])
    ev_ids = {e["id"] for e in spec.get("evidence", [])}
    if ev_ids:
        for collection in ("entities", "relations", "data"):
            for item in spec.get(collection, []):
                for ev in item.get("evidence", []):
                    if ev not in ev_ids:
                        errors.append("%s %s references missing evidence %s" % (collection[:-1], item.get("id"), ev))
    else:
        refs = [ev for c in ("entities", "relations", "data") for item in spec.get(c, []) for ev in item.get("evidence", [])]
        if refs:
            warnings.append("evidence references exist but no evidence list was provided")
    # Every entity should have at least one evidence reference unless explicitly marked as a label-only container.
    for ent in spec.get("entities", []):
        if not ent.get("evidence") and ent.get("type") != "compartment":
            warnings.append("entity %s (%s) has no evidence reference" % (ent["id"], ent["label"]))
    # Color consistency: same type should share a color unless explicitly overridden.
    for typ, color in spec.get("type_colors", {}).items():
        for ent in spec.get("entities", []):
            if ent["type"] == typ and ent.get("color") and ent["color"] != color:
                warnings.append("entity %s color %s differs from type color %s for %s" % (ent["id"], ent["color"], color, typ))
    # A panel with both a mechanism and a chart tends to collide; warn early.
    for panel in spec.get("panels", []):
        has_entities = any(e.get("panel") == panel.get("id") for e in spec.get("entities", []))
        has_data = any(d.get("panel") == panel.get("id") for d in spec.get("data", []))
        if has_entities and has_data:
            warnings.append("panel %s has both entities and data; use separate panels for clarity" % panel.get("id"))
    # Data series require categories of equal length.
    for d in spec.get("data", []):
        if not d.get("series"):
            warnings.append("data %s has no series" % d.get("id"))
        cats = d.get("categories") or []
        for s in d.get("series", []):
            vals = s.get("values") or []
            if cats and len(vals) != len(cats):
                warnings.append("data %s series %s has %d values for %d categories" % (d["id"], s.get("label", "?"), len(vals), len(cats)))
    return errors, warnings


def nice_ticks(lo, hi, count=5):
    if hi <= lo:
        hi = lo + 1.0
    span = hi - lo
    raw = span / max(1, count - 1)
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    for mult in (1, 2, 2.5, 5, 10):
        step = mult * mag
        if span / step <= count + 1:
            break
    start = math.floor(lo / step) * step
    end = math.ceil(hi / step) * step
    ticks = []
    v = start
    while v <= end + step * 0.5:
        ticks.append(round(v, 10))
        v += step
    return ticks


def slug(text, fallback="item"):
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(text or "")).strip("-").lower()
    return s or fallback
