#!/usr/bin/env python3
"""Bind style.json tokens to annotated SVG elements; detect and repair drift.

Two modes:
  --check  report blocking deviations (exit 0 clean, 1 blocked)
  --apply  repair them in place, idempotently (exit 0 repaired, 2 refused)

Only the annotated semantic subset is bound: a node label's font size and text
colour, a node's main graphic stroke colour and width, and edge/arrow colour and
width. Paint values of ``none`` or ``url(#...)`` are exemptions. Text outside
node groups is advisory only; icon sub-elements inside node groups are never
read or written. Files are edited in place at the byte level, so a repair diff
contains presentation attributes and nothing else.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
from xml.sax.saxutils import unescape as xml_unescape

from contract import load_json, output_path, write_json

WHITELIST = ("fill", "stroke", "stroke-width", "font-size", "font-family", "font-weight", "stroke-dasharray")
SHAPE_TAGS = {"rect", "circle", "ellipse", "polygon", "path", "polyline", "line"}
PAINT_PROPS = ("fill", "stroke")
NAME_RE = re.compile(r"[A-Za-z_:][-A-Za-z0-9_:.]*")
MARKER_RE = re.compile(r"url\(\s*['\"]?#([^)'\"]+)['\"]?\s*\)")
WS = " \t\r\n"
BOM = b"\xef\xbb\xbf"


class SvgError(ValueError):
    """Input that cannot be parsed or edited safely."""


class Attr:
    __slots__ = ("name", "value", "vstart", "vend")

    def __init__(self, name, value, vstart, vend):
        self.name = name
        self.value = value
        self.vstart = vstart
        self.vend = vend


class Element:
    __slots__ = ("name", "local", "attrs", "parent", "children", "text_parts",
                 "self_closing", "insert_at", "start")

    def __init__(self, name, attrs, parent, self_closing, insert_at, start):
        self.name = name
        self.local = name.split(":", 1)[-1]
        self.attrs = attrs
        self.parent = parent
        self.children = []
        self.text_parts = []
        self.self_closing = self_closing
        self.insert_at = insert_at
        self.start = start

    def get(self, name):
        attr = self.attrs.get(name)
        return attr.value if attr is not None else None

    def descendants(self):
        for child in self.children:
            yield child
            for nested in child.descendants():
                yield nested

    def contains(self, other):
        node = other.parent
        while node is not None:
            if node is self:
                return True
            node = node.parent
        return False


class Doc:
    def __init__(self, root, elements):
        self.root = root
        self.elements = elements
        self.by_id = {el.get("id"): el for el in elements if el.get("id")}


def _read_tag(text, start):
    n = len(text)
    p = start + 1
    closing = False
    if p < n and text[p] == "/":
        closing = True
        p += 1
    match = NAME_RE.match(text, p)
    if not match:
        raise SvgError("malformed tag at offset %d" % start)
    name = match.group()
    p = match.end()
    insert_at = p
    attrs = {}
    self_closing = False
    while True:
        while p < n and text[p] in WS:
            p += 1
        if p >= n:
            raise SvgError("unterminated tag <%s>" % name)
        if text[p] == ">":
            break
        if text[p] == "/":
            if p + 1 < n and text[p + 1] == ">":
                self_closing = True
                p += 1
                break
            raise SvgError("stray '/' in tag <%s>" % name)
        match = NAME_RE.match(text, p)
        if not match:
            raise SvgError("malformed attribute in tag <%s>" % name)
        attr_name = match.group()
        p = match.end()
        scan = p
        while scan < n and text[scan] in WS:
            scan += 1
        if scan < n and text[scan] == "=":
            scan += 1
            while scan < n and text[scan] in WS:
                scan += 1
            if scan >= n or text[scan] not in "\"'":
                raise SvgError("unquoted attribute value: %s" % attr_name)
            quote = text[scan]
            vstart = scan + 1
            vend = text.find(quote, vstart)
            if vend < 0:
                raise SvgError("unterminated attribute value: %s" % attr_name)
            attrs[attr_name] = Attr(attr_name, text[vstart:vend], vstart, vend)
            p = vend + 1
            insert_at = p
        else:
            attrs[attr_name] = Attr(attr_name, None, None, None)
            insert_at = p
            p = scan
    return {"end": p, "closing": closing, "name": name, "attrs": attrs,
            "self_closing": self_closing, "insert_at": insert_at}


def _skip_declaration(text, start):
    """Skip <!DOCTYPE ...> including an internal subset in brackets."""
    p = start + 2
    depth = 0
    quote = None
    while p < len(text):
        char = text[p]
        if quote:
            if char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth = max(0, depth - 1)
        elif char == ">" and depth == 0:
            return p + 1
        p += 1
    raise SvgError("unterminated declaration")


def parse_svg(text):
    elements = []
    stack = []
    root = None
    pos = 0
    last_end = 0
    n = len(text)
    while True:
        j = text.find("<", pos)
        if j < 0:
            break
        if j > last_end and stack:
            stack[-1].text_parts.append((last_end, j))
        if text.startswith("<!--", j):
            k = text.find("-->", j + 4)
            if k < 0:
                raise SvgError("unterminated comment")
            pos = last_end = k + 3
            continue
        if text.startswith("<![CDATA[", j):
            k = text.find("]]>", j + 9)
            if k < 0:
                raise SvgError("unterminated CDATA section")
            if stack:
                stack[-1].text_parts.append((j + 9, k))
            pos = last_end = k + 3
            continue
        if text.startswith("<?", j):
            k = text.find("?>", j + 2)
            if k < 0:
                raise SvgError("unterminated processing instruction")
            pos = last_end = k + 2
            continue
        if text.startswith("<!", j):
            pos = last_end = _skip_declaration(text, j)
            continue
        tag = _read_tag(text, j)
        if tag["closing"]:
            if not stack or stack[-1].name != tag["name"]:
                raise SvgError("mismatched closing tag </%s>" % tag["name"])
            stack.pop()
        else:
            parent = stack[-1] if stack else None
            element = Element(tag["name"], tag["attrs"], parent, tag["self_closing"],
                              tag["insert_at"], j)
            if parent is None:
                if root is not None:
                    raise SvgError("multiple root elements")
                root = element
            else:
                parent.children.append(element)
            elements.append(element)
            if not tag["self_closing"]:
                stack.append(element)
        pos = last_end = tag["end"] + 1
    if stack:
        raise SvgError("unclosed element <%s>" % stack[-1].name)
    if root is None:
        raise SvgError("no root element")
    return Doc(root, elements)


def _content(element, text):
    spans = list(element.text_parts)
    for child in element.descendants():
        spans.extend(child.text_parts)
    spans.sort()
    raw = "".join(text[a:b] for a, b in spans)
    return " ".join(xml_unescape(raw).split())


def _num(value):
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _num_str(value):
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return ("%.6f" % number).rstrip("0").rstrip(".")


def _expected_str(prop, expected):
    return _num_str(expected) if prop in ("stroke-width", "font-size") else str(expected)


def _same(prop, expected, actual):
    if actual is None:
        return False
    if prop in ("stroke-width", "font-size"):
        actual_num = _num(actual)
        return actual_num is not None and abs(actual_num - float(expected)) < 1e-9
    if prop in PAINT_PROPS:
        return str(actual).strip().lower() == str(expected).strip().lower()
    return str(actual).strip() == str(expected).strip()


def _exempt_paint(value):
    if value is None:
        return False
    paint = str(value).strip().lower()
    return paint == "none" or paint.startswith("url(")


def _inline_decl(element, prop):
    """Return (value, (start, end)) for prop declared in the element's own style."""
    attr = element.attrs.get("style")
    if attr is None or not attr.value:
        return None
    offset = 0
    for part in attr.value.split(";"):
        key, sep, value = part.partition(":")
        if sep and key.strip().lower() == prop:
            leading = len(key) + 1
            stripped = value.strip()
            begin = offset + leading + (len(value) - len(value.lstrip()))
            return stripped, (attr.vstart + begin, attr.vstart + begin + len(stripped))
        offset += len(part) + 1
    return None


def _effective(element, prop):
    current = element
    while current is not None:
        decl = _inline_decl(current, prop)
        if decl is not None:
            return decl[0]
        attr = current.attrs.get(prop)
        if attr is not None and attr.value is not None:
            return attr.value
        current = current.parent
    return None


def _line_of(text, offset):
    return text.count("\n", 0, max(0, offset)) + 1


def resolve_style(style):
    """Resolve every token the binding needs; raise SvgError when unusable."""
    palette = style.get("palette")
    typography = style.get("typography")
    strokes = style.get("strokes")
    if not isinstance(palette, dict) or not isinstance(typography, dict) or not isinstance(strokes, dict):
        raise SvgError("style.json lacks palette/typography/strokes objects")
    values = {}
    for name in ("label_size", "title_size", "annotation_size"):
        number = _num(typography.get(name))
        if number is None or number <= 0:
            raise SvgError("style.typography.%s must be a positive number" % name)
        values[name] = number
    for name in ("default_width", "arrow_width"):
        number = _num(strokes.get(name))
        if number is None or number <= 0:
            raise SvgError("style.strokes.%s must be a positive number" % name)
        values[name] = number
    for name in ("fill", "stroke", "text_color"):
        for token, rule in (style.get("object_styles") or {}).items():
            if not isinstance(rule, dict) or rule.get(name) not in palette:
                raise SvgError("style.object_styles.%s.%s is not a palette key" % (token, name))
    edge_key = strokes.get("color") or "accent"
    if edge_key not in palette:
        raise SvgError("style.strokes.color %r is not a palette key" % edge_key)
    values["edge_color"] = palette[edge_key]
    values["rules"] = {
        token: {name: palette[rule[name]] for name in ("fill", "stroke", "text_color")}
        for token, rule in (style.get("object_styles") or {}).items()
    }
    return values


def _element_label(element, text):
    if element.get("id"):
        return element.get("id")
    return "<%s@line%d>" % (element.local, _line_of(text, element.start))


def _inline_hazards(doc):
    hazards = []
    for element in doc.elements:
        attr = element.attrs.get("style")
        if attr is None or not attr.value:
            continue
        for part in attr.value.split(";"):
            key = part.partition(":")[0].strip().lower()
            if key in ("display", "visibility"):
                hazards.append(element.get("id") or element.local)
                break
    return hazards


def _target(targets, target_id, kind, element, text):
    if target_id not in targets:
        targets[target_id] = {"id": target_id, "binding": kind,
                              "element": _element_label(element, text),
                              "items": [], "deviations": []}
    return targets[target_id]


def _note(advisories, figure_id, element, message, text):
    advisories.append({"figure_id": figure_id, "element": _element_label(element, text),
                       "message": message})


def build_bindings(doc, tokens, figure_id, figure, text):
    labels = {}
    if isinstance(figure, dict):
        for node in figure.get("nodes") or []:
            if isinstance(node, dict) and isinstance(node.get("label"), str):
                labels[node.get("id")] = node["label"]
    targets = {}
    advisories = []
    exemptions = []
    for element in doc.elements:
        node_id = element.get("data-node-id")
        edge_id = element.get("data-edge-id")
        if node_id is not None:
            token = element.get("data-style-token")
            rule = tokens["rules"].get(token) if token else None
            if rule is None:
                _note(advisories, figure_id, element,
                      "node %s has no resolvable data-style-token; not bound" % node_id, text)
                continue
            shapes = ([element] if element.local in SHAPE_TAGS else []) + \
                     [item for item in element.descendants() if item.local in SHAPE_TAGS]
            label_target = _target(targets, "style_bind:%s:%s:label" % (figure_id, node_id),
                                   "label", element, text)
            wanted = labels.get(node_id)
            texts = [item for item in element.descendants() if item.local == "text"]
            matched = [item for item in texts
                       if wanted is not None and wanted.strip() in _content(item, text)]
            if not matched:
                _note(advisories, figure_id, element,
                      "node %s label %r not found in a group text element; typography not bound"
                      % (node_id, wanted), text)
            for item in matched:
                label_target["items"].append({"element": item, "prop": "font-size",
                                              "expected": tokens["label_size"]})
                if _exempt_paint(_effective(item, "fill")):
                    exemptions.append({"figure_id": figure_id,
                                       "element": _element_label(item, text), "attribute": "fill",
                                       "value": _effective(item, "fill"),
                                       "reason": "paint is none or url(#...)"})
                else:
                    label_target["items"].append({"element": item, "prop": "fill",
                                                  "expected": rule["text_color"]})
            if not shapes:
                _note(advisories, figure_id, element,
                      "node %s has no graphic element; stroke not bound" % node_id, text)
            else:
                shape_target = _target(targets, "style_bind:%s:%s:shape" % (figure_id, node_id),
                                       "shape", element, text)
                main = shapes[0]
                if _exempt_paint(_effective(main, "stroke")):
                    exemptions.append({"figure_id": figure_id,
                                       "element": _element_label(main, text), "attribute": "stroke",
                                       "value": _effective(main, "stroke"),
                                       "reason": "paint is none or url(#...)"})
                else:
                    shape_target["items"].append({"element": main, "prop": "stroke",
                                                  "expected": rule["stroke"]})
                    shape_target["items"].append({"element": main, "prop": "stroke-width",
                                                  "expected": tokens["default_width"]})
        elif edge_id is not None:
            shapes = ([element] if element.local in SHAPE_TAGS else []) + \
                     [item for item in element.descendants() if item.local in SHAPE_TAGS]
            if not shapes:
                _note(advisories, figure_id, element,
                      "edge %s has no drawn element; colour not bound" % edge_id, text)
                continue
            edge_target = _target(targets, "style_bind:%s:%s:edge" % (figure_id, edge_id),
                                  "edge", element, text)
            for shape in shapes:
                if _exempt_paint(_effective(shape, "stroke")):
                    exemptions.append({"figure_id": figure_id,
                                       "element": _element_label(shape, text), "attribute": "stroke",
                                       "value": _effective(shape, "stroke"),
                                       "reason": "paint is none or url(#...)"})
                else:
                    edge_target["items"].append({"element": shape, "prop": "stroke",
                                                 "expected": tokens["edge_color"]})
                    edge_target["items"].append({"element": shape, "prop": "stroke-width",
                                                 "expected": tokens["arrow_width"]})
                marker_ref = shape.get("marker-end") or element.get("marker-end")
                if not marker_ref:
                    continue
                found = MARKER_RE.search(marker_ref)
                marker = doc.by_id.get(found.group(1)) if found else None
                if marker is None:
                    _note(advisories, figure_id, shape,
                          "marker %r not found; arrowhead fill not bound" % marker_ref, text)
                    continue
                paths = [marker] if marker.local == "path" else []
                paths += [item for item in marker.descendants() if item.local == "path"]
                for path in paths:
                    if _exempt_paint(_effective(path, "fill")):
                        exemptions.append({"figure_id": figure_id,
                                           "element": _element_label(path, text), "attribute": "fill",
                                           "value": _effective(path, "fill"),
                                           "reason": "paint is none or url(#...)"})
                    else:
                        edge_target["items"].append({"element": path, "prop": "fill",
                                                     "expected": tokens["edge_color"]})
    node_groups = [el for el in doc.elements if el.get("data-node-id") is not None]
    allowed_sizes = {tokens["label_size"], tokens["title_size"], tokens["annotation_size"]}
    for element in doc.elements:
        if element.local != "text" or any(group.contains(element) for group in node_groups):
            continue
        if any(ancestor.local in ("defs", "marker", "clipPath", "mask") for ancestor in _ancestors(element)):
            continue
        size = _effective(element, "font-size")
        if size is not None and _num(size) not in allowed_sizes:
            _note(advisories, figure_id, element,
                  "text outside node groups uses font-size %s (advisory only)" % size, text)
    for target in targets.values():
        for item in target["items"]:
            actual = _effective(item["element"], item["prop"])
            if not _same(item["prop"], item["expected"], actual):
                target["deviations"].append({
                    "attribute": item["prop"],
                    "expected": _expected_str(item["prop"], item["expected"]),
                    "actual": actual})
    return targets, advisories, exemptions


def _ancestors(element):
    node = element.parent
    while node is not None:
        yield node
        node = node.parent


def check_document(doc, tokens, figure_id, figure, text):
    targets, advisories, exemptions = build_bindings(doc, tokens, figure_id, figure, text)
    ordered = []
    items_by_target = {}
    for target in targets.values():
        target["ok"] = not target["deviations"]
        detail = "%s bound" % target["binding"] if target["ok"] else "; ".join(
            "%s expected %s, got %s" % (dev["attribute"], dev["expected"], dev["actual"])
            for dev in target["deviations"])
        ordered.append({"id": target["id"], "figure_id": figure_id,
                        "binding": target["binding"], "element": target["element"],
                        "ok": target["ok"], "deviations": target["deviations"],
                        "detail": detail})
        items_by_target[target["id"]] = target["items"]
    blockers = [item for item in ordered if not item["ok"]]
    hazards = _inline_hazards(doc)
    if hazards:
        blockers.append({"id": "style_bind:%s:inline_visibility" % figure_id,
                         "figure_id": figure_id, "binding": "safety",
                         "element": ", ".join(hazards[:5]),
                         "ok": False, "deviations": [],
                         "detail": "inline style declares display/visibility"})
    return {"figure_id": figure_id, "targets": ordered, "blockers": blockers,
            "advisories": advisories, "exemptions": exemptions,
            "hazards": hazards}, items_by_target


def _edit_list(items_by_target, targets, text, figure_id):
    edits = []
    changes = []
    for target in targets:
        if target["ok"]:
            continue
        attributes = []
        for item in items_by_target[target["id"]]:
            element, prop, expected = item["element"], item["prop"], item["expected"]
            actual = _effective(element, prop)
            if _same(prop, expected, actual):
                continue
            if prop not in WHITELIST:
                raise SvgError("refusing to write non-whitelisted property %s" % prop)
            wanted = _expected_str(prop, expected)
            attr = element.attrs.get(prop)
            line = _line_of(text, element.start)
            decl = _inline_decl(element, prop)
            if decl is not None:
                before, (begin, end) = decl
                edits.append((begin, end, wanted, len(changes)))
                location = "inline-style"
            elif attr is not None and attr.value is not None:
                edits.append((attr.vstart, attr.vend, wanted, len(changes)))
                location = "attribute"
                before = attr.value
            elif attr is not None:
                raise SvgError("attribute %s has no value; refusing to edit" % prop)
            else:
                before = None
                token = ' %s="%s"' % (prop, xml_escape(wanted, {'"': "&quot;"}))
                edits.append((element.insert_at, element.insert_at, token, len(changes)))
                location = "added-attribute"
            attributes.append({"name": prop, "before": before, "after": wanted,
                               "location": location, "line": line})
        changes.append({"figure_id": figure_id, "target": target["id"],
                        "element": target["element"], "binding": target["binding"],
                        "attributes": attributes})
    return edits, changes


def _apply_edits(text, edits):
    ordered = sorted(enumerate(edits), key=lambda pair: (pair[1][0], pair[1][3]), reverse=True)
    output = text
    for _, (start, end, replacement, _seq) in ordered:
        output = output[:start] + replacement + output[end:]
    return output


def read_svg(path):
    raw = Path(path).read_bytes()
    bom = raw.startswith(BOM)
    if bom:
        raw = raw[len(BOM):]
    try:
        return raw.decode("utf-8"), bom
    except UnicodeDecodeError as exc:
        raise SvgError("SVG is not UTF-8: %s" % exc)


def inspect_svg_file(path, figure_id, figure, style):
    text, _ = read_svg(path)
    result, _ = check_document(parse_svg(text), resolve_style(style), figure_id, figure, text)
    return result


def _figure_paths(mapping, output_dir):
    paths = []
    for figure in mapping.get("figures", []):
        figure_id = figure.get("id") if isinstance(figure, dict) else None
        if not figure_id:
            continue
        try:
            paths.append((figure, output_path(output_dir, figure["svg"])))
        except Exception as exc:
            paths.append((figure, exc))
    return paths


def run(mode, style, mapping, output_dir):
    report = {"ok": False, "command": mode, "model_calls": 0,
              "style": str(style), "mapping": str(mapping), "output": str(output_dir),
              "blockers": [], "advisories": [], "exemptions": [], "changes": [],
              "targets": [], "summary": {}}
    try:
        style_data = load_json(style)
        mapping_data = load_json(mapping)
        tokens = resolve_style(style_data)
    except Exception as exc:
        report["error"] = str(exc)
        report["summary"] = {"figures": 0, "targets": 0, "blockers": 1,
                             "advisories": 0, "exemptions": 0, "changes": 0}
        return report, (2 if mode == "apply" else 1)
    if not isinstance(mapping_data, dict):
        report["error"] = "mapping must be a JSON object"
        return report, 2
    pending = []
    errors = []
    for figure, path in _figure_paths(mapping_data, output_dir):
        figure_id = figure.get("id", "?")
        if isinstance(path, Exception) or not Path(path).is_file():
            errors.append("figure %s: SVG not readable: %s" % (figure_id, path))
            continue
        try:
            text, bom = read_svg(path)
            doc = parse_svg(text)
            result, items_by_target = check_document(doc, tokens, figure_id, figure, text)
        except Exception as exc:
            errors.append("figure %s: %s" % (figure_id, exc))
            continue
        report["blockers"].extend(result["blockers"])
        report["advisories"].extend(result["advisories"])
        report["exemptions"].extend(result["exemptions"])
        report["targets"].extend(result["targets"])
        if mode == "apply":
            if result["hazards"]:
                errors.append("figure %s: inline display/visibility on %s"
                              % (figure_id, ", ".join(result["hazards"])))
                continue
            try:
                edits, changes = _edit_list(items_by_target, result["targets"], text, figure_id)
            except SvgError as exc:
                errors.append("figure %s: %s" % (figure_id, exc))
                continue
            if edits:
                pending.append((Path(path), _apply_edits(text, edits), bom, changes))
            report["changes"].extend(changes)
    if errors:
        report["error"] = "; ".join(errors)
        report["ok"] = False
        report["summary"] = {"figures": len({target["figure_id"] for target in report["targets"]}),
                             "targets": len(report["targets"]),
                             "blockers": len(report["blockers"]), "advisories": len(report["advisories"]),
                             "exemptions": len(report["exemptions"]), "changes": 0}
        return report, (2 if mode == "apply" else 1)
    if mode == "apply":
        for path, text, bom, _changes in pending:
            data = text.encode("utf-8")
            path.write_bytes((BOM + data) if bom else data)
        report["ok"] = True
        report["repaired"] = len(report["changes"])
    else:
        report["ok"] = not report["blockers"]
    report["summary"] = {"figures": len({target["figure_id"] for target in report["targets"]}),
                         "targets": len(report["targets"]), "blockers": len(report["blockers"]),
                         "advisories": len(report["advisories"]),
                         "exemptions": len(report["exemptions"]),
                         "changes": len(report["changes"])}
    return report, (0 if report["ok"] else 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report blocking deviations")
    parser.add_argument("--apply", action="store_true", help="Repair deviations in place")
    parser.add_argument("--style", required=True)
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--report")
    args = parser.parse_args(argv)
    if args.check == args.apply:
        parser.error("choose exactly one of --check or --apply")
    mode = "apply" if args.apply else "check"
    report, code = run(mode, Path(args.style), Path(args.mapping), Path(args.output))
    if args.report:
        write_json(args.report, report)
    print(json.dumps({"ok": report["ok"], "command": report["command"],
                      "summary": report.get("summary"), "changes": report.get("changes", []),
                      "blockers": report.get("blockers", []),
                      "advisories": report.get("advisories", []),
                      "exemptions": report.get("exemptions", []),
                      "error": report.get("error")}, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
