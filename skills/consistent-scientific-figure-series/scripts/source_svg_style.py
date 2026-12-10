#!/usr/bin/env python3
"""Style an annotated editable source SVG without changing its semantic geometry."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from contract import load_json, write_json

SVG_NS = "http://www.w3.org/2000/svg"
STYLE_PROPERTIES = {
    "color", "fill", "fill-opacity", "font-family", "font-size", "font-style",
    "font-weight", "opacity", "paint-order", "stroke", "stroke-dasharray",
    "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "stroke-opacity",
    "stroke-width", "vector-effect",
}
STYLE_ATTRIBUTES = STYLE_PROPERTIES | {"style"}
GRAPHIC_TAGS = {"circle", "ellipse", "line", "path", "polygon", "polyline", "rect"}


def local(element):
    return element.tag.split("}")[-1] if isinstance(element.tag, str) else "comment"


def parse_svg(path):
    raw = Path(path).read_bytes()
    if b"<!DOCTYPE" in raw.upper():
        raise ValueError("DTD/entity-bearing SVG is outside this editor's safe subset")
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.fromstring(raw, parser=parser)
    if local(root) != "svg":
        raise ValueError("source root is not svg")
    return root


def parse_inline_style(value):
    declarations = {}
    for item in (value or "").split(";"):
        if not item.strip():
            continue
        key, separator, val = item.partition(":")
        key = key.strip().lower()
        if not separator or not key or not val.strip():
            raise ValueError("malformed inline style declaration: " + item.strip())
        declarations[key] = val.strip()
    return declarations


def dump_inline_style(declarations):
    return "; ".join(key + ": " + declarations[key] for key in sorted(declarations))


def set_style(element, name, value):
    """Set presentation style and remove only the conflicting inline declaration."""
    element.set(name, str(value))
    inline = element.get("style")
    if inline is not None:
        declarations = parse_inline_style(inline)
        declarations.pop(name, None)
        if declarations:
            element.set("style", dump_inline_style(declarations))
        else:
            del element.attrib["style"]


def set_dash(element, line_style, dash):
    if line_style == "solid":
        element.attrib.pop("stroke-dasharray", None)
        if element.get("style") is not None:
            declarations = parse_inline_style(element.get("style"))
            declarations.pop("stroke-dasharray", None)
            if declarations:
                element.set("style", dump_inline_style(declarations))
            else:
                del element.attrib["style"]
    else:
        set_style(element, "stroke-dasharray", dash)


def apply_styles(root, figure, mapping, style):
    objects = {item["id"]: item for item in mapping["objects"]}
    nodes = {item["id"]: item for item in figure["nodes"]}
    edges = {item["id"]: item for item in figure["edges"]}
    set_style(root, "font-family", style["typography"]["font_family"])

    for element in root.iter():
        if local(element) == "text":
            set_style(element, "font-family", style["typography"]["font_family"])

    for element in root.iter():
        node_id = element.get("data-node-id")
        if node_id is None:
            continue
        if node_id not in nodes:
            raise ValueError("source contains unmapped node id: " + node_id)
        node = nodes[node_id]
        obj = objects[node["object_id"]]
        rule = style["object_styles"][obj["style_token"]]
        for child in element.iter():
            if local(child) in GRAPHIC_TAGS:
                set_style(child, "fill", style["palette"][rule["fill"]])
                set_style(child, "stroke", style["palette"][rule["stroke"]])
                set_style(child, "stroke-width", style["strokes"]["default_width"])
                set_dash(child, rule["line_style"], style["strokes"]["dash"])
            elif local(child) == "text":
                set_style(child, "fill", style["palette"][rule["text_color"]])
                set_style(child, "font-size", style["typography"]["label_size"])
                set_style(child, "font-weight", style["typography"]["font_weight"])

    for element in root.iter():
        edge_id = element.get("data-edge-id")
        if edge_id is None:
            continue
        if edge_id not in edges:
            raise ValueError("source contains unmapped edge id: " + edge_id)
        edge = edges[edge_id]
        source_node = nodes[edge["source"]]
        obj = objects[source_node["object_id"]]
        rule = style["object_styles"][obj["style_token"]]
        for child in element.iter():
            if local(child) in GRAPHIC_TAGS:
                set_style(child, "stroke", style["palette"][rule["stroke"]])
                set_style(child, "stroke-width", style["strokes"]["arrow_width"])
                set_dash(child, rule["line_style"], style["strokes"]["dash"])


def style_changes(before, after, path, errors):
    try:
        old = parse_inline_style(before or "")
        new = parse_inline_style(after or "")
    except ValueError as exc:
        errors.append(path + ": " + str(exc))
        return set()
    changed = {key for key in set(old) | set(new) if old.get(key) != new.get(key)}
    for key in sorted(changed - STYLE_PROPERTIES):
        errors.append(path + ": forbidden inline style change: " + key)
    return changed


def compare_trees(source, target):
    """Return audit errors and changed style properties; every other difference fails."""
    errors = []
    changed_properties = set()
    counts = {"elements": 0, "text_values": 0}

    def walk(left, right, path):
        counts["elements"] += 1
        if left.tag != right.tag:
            errors.append(path + ": element/tag changed")
            return
        if left.text != right.text:
            errors.append(path + ": text changed")
        if left.tail != right.tail:
            errors.append(path + ": tail text changed")
        counts["text_values"] += 2
        before = dict(left.attrib)
        after = dict(right.attrib)
        old_style = before.pop("style", None)
        new_style = after.pop("style", None)
        if old_style != new_style:
            changed_properties.update(style_changes(old_style, new_style, path, errors))
        for key in sorted(set(before) | set(after)):
            if key not in STYLE_ATTRIBUTES:
                if before.get(key) != after.get(key):
                    errors.append(path + ": protected attribute changed: " + key)
            elif before.get(key) != after.get(key):
                changed_properties.add(key)
        if len(left) != len(right):
            errors.append(path + ": child count changed")
            return
        for index, (left_child, right_child) in enumerate(zip(left, right)):
            walk(left_child, right_child, path + "/" + local(left_child) + "[" + str(index) + "]")

    walk(source, target, "svg[0]")
    return errors, changed_properties, counts


def inventory(root):
    return {
        "node_ids": [e.get("data-node-id") for e in root.iter() if e.get("data-node-id")],
        "edge_ids": [e.get("data-edge-id") for e in root.iter() if e.get("data-edge-id")],
        "xml_ids": [e.get("id") for e in root.iter() if e.get("id")],
        "texts": ["".join(e.itertext()) for e in root.iter() if local(e) in ("text", "title")],
    }


def audit(source_root, output_root):
    errors, changed, counts = compare_trees(source_root, output_root)
    before = inventory(source_root)
    after = inventory(output_root)
    for key in ("node_ids", "edge_ids", "xml_ids", "texts"):
        if before[key] != after[key]:
            errors.append("protected inventory changed: " + key)
    return errors, sorted(changed), counts, before


def figure_context(mapping, figure_id):
    matches = [figure for figure in mapping.get("figures", []) if figure.get("id") == figure_id]
    if len(matches) != 1:
        raise ValueError("figure-id must select exactly one mapped figure")
    figure = matches[0]
    if figure.get("operation") not in ("restyle", "replace", "add"):
        raise ValueError("source style editing applies to restyle/replace/add, not preserve")
    return figure


def write_svg(path, root):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.register_namespace("", SVG_NS)
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True, short_empty_elements=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data + b"\n")
    temporary.replace(path)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="Authoritative annotated editable SVG")
    parser.add_argument("--output", required=True, help="Edited SVG in edit mode; final SVG in --check mode")
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--style", required=True)
    parser.add_argument("--figure-id", required=True)
    parser.add_argument("--check", action="store_true", help="Audit only; never modify output")
    parser.add_argument("--report", required=True, help="JSON audit report outside the submission package")
    args = parser.parse_args(argv)
    report_path = Path(args.report)
    try:
        mapping = load_json(args.mapping)
        style = load_json(args.style)
        figure = figure_context(mapping, args.figure_id)
        source_root = parse_svg(args.source)
        if not args.check:
            output_root = copy.deepcopy(source_root)
            apply_styles(output_root, figure, mapping, style)
            write_svg(args.output, output_root)
        output_root = parse_svg(args.output)
        errors, changed, counts, before = audit(source_root, output_root)
        report = {
            "ok": not errors,
            "mode": "check" if args.check else "source-preserving-style-edit",
            "figure_id": args.figure_id,
            "operation": figure["operation"],
            "source_sha256": sha256(args.source),
            "output_sha256": sha256(args.output),
            "changed_style_properties": changed,
            "protected": {
                "element_count": counts["elements"],
                "node_ids": before["node_ids"],
                "edge_ids": before["edge_ids"],
                "xml_ids": before["xml_ids"],
                "text_count": len(before["texts"]),
                "geometry_and_non_style_attributes_unchanged": not any(
                    "protected attribute changed" in error for error in errors),
            },
            "errors": errors,
        }
    except Exception as exc:
        report = {"ok": False, "mode": "check" if args.check else "source-preserving-style-edit",
                  "figure_id": args.figure_id, "errors": [str(exc)]}
    write_json(report_path, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
