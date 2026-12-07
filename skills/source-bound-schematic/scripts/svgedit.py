"""Source-preserving SVG edits with an explicit change log."""
from __future__ import annotations

import copy
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)


def _q(tag):
    return "{%s}%s" % (NS, tag)


def _norm(text):
    return " ".join((text or "").split()).strip()


def _element_text(el):
    return _norm("".join(el.itertext()))


def _find_by_id(root, eid):
    for el in root.iter():
        if el.get("id") == eid:
            return el
    return None


def _find_text(root, old, eid=None):
    if eid:
        el = _find_by_id(root, eid)
        if el is not None and el.tag == _q("text"):
            return el
    for el in root.iter(_q("text")):
        if _element_text(el) == _norm(old):
            return el
    return None


def _replace_text_content(el, new):
    # Keep the first tspan's style; drop other tspans and set a single text run.
    tspans = list(el.findall(_q("tspan")))
    for extra in tspans[1:]:
        el.remove(extra)
    if tspans:
        tspans[0].text = new
        tspans[0].set("x", tspans[0].get("x") or el.get("x", "0"))
        tspans[0].set("dy", "0")
    else:
        el.text = new


def apply_edits(source_svg, edits, out_svg, work_dir):
    source_svg, out_svg = Path(source_svg), Path(out_svg)
    tree = ET.parse(str(source_svg))
    root = tree.getroot()
    changes = []
    for i, op in enumerate(edits or []):
        if not isinstance(op, dict):
            changes.append({"index": i, "op": "invalid", "ok": False, "detail": "not an object"})
            continue
        kind = op.get("op") or op.get("operation")
        eid = op.get("id")
        record = {"index": i, "op": kind, "id": eid, "ok": False}
        try:
            if kind == "replace_text":
                old, new = op.get("old", ""), op.get("new", "")
                el = _find_text(root, old, eid)
                if el is None:
                    record["detail"] = "text not found: %s" % old
                else:
                    before = _element_text(el)
                    _replace_text_content(el, str(new))
                    record.update({"ok": True, "old": before, "new": str(new)})
            elif kind in ("set_attr", "set_attribute"):
                el = _find_by_id(root, eid)
                if el is None:
                    record["detail"] = "id not found: %s" % eid
                else:
                    attr, value = op.get("attr") or op.get("name"), op.get("value")
                    before = el.get(attr)
                    el.set(str(attr), str(value))
                    record.update({"ok": True, "attr": attr, "old": before, "new": value})
            elif kind == "move":
                el = _find_by_id(root, eid)
                if el is None:
                    record["detail"] = "id not found: %s" % eid
                else:
                    dx, dy = float(op.get("dx", 0)), float(op.get("dy", 0))
                    old_transform = el.get("transform", "")
                    el.set("transform", (old_transform + " " if old_transform else "") + "translate(%.2f %.2f)" % (dx, dy))
                    record.update({"ok": True, "old": old_transform, "new": el.get("transform")})
            elif kind == "remove":
                parent = None
                for p in root.iter():
                    for child in list(p):
                        if child is not None and child.get("id") == eid:
                            parent = p
                            break
                    if parent is not None:
                        break
                if parent is None:
                    record["detail"] = "id not found: %s" % eid
                else:
                    parent.remove(_find_by_id(root, eid))
                    record.update({"ok": True})
            elif kind in ("reverse_arrow", "toggle_arrow"):
                el = _find_by_id(root, eid)
                if el is None:
                    record["detail"] = "id not found: %s" % eid
                else:
                    target = el
                    if el.tag == _q("g"):
                        for cand in el.iter(_q("path")):
                            if cand.get("marker-end") or cand.get("marker-start"):
                                target = cand
                                break
                    before = target.get("marker-end")
                    if before:
                        target.set("marker-start", before)
                        target.attrib.pop("marker-end", None)
                    elif target.get("marker-start"):
                        target.set("marker-end", target.get("marker-start"))
                        target.attrib.pop("marker-start", None)
                    record.update({"ok": True, "target_id": target.get("id"), "old": before, "new": target.get("marker-end") or target.get("marker-start")})
            elif kind == "add_text":
                el = ET.SubElement(root, _q("text"))
                el.set("id", str(op.get("new_id") or "added-text-%d" % i))
                el.set("x", str(op.get("x", 0))); el.set("y", str(op.get("y", 0)))
                el.set("font-family", str(op.get("font_family", "Arial")))
                el.set("font-size", str(op.get("font_size", 12)))
                el.set("fill", str(op.get("fill", "#111111")))
                el.text = str(op.get("text", ""))
                record.update({"ok": True, "new": el.text})
            else:
                record["detail"] = "unknown operation"
        except Exception as exc:
            record["detail"] = str(exc)
        changes.append(record)
    out_svg.parent.mkdir(parents=True, exist_ok=True)
    tree.write(str(out_svg), encoding="utf-8", xml_declaration=True)
    return changes
