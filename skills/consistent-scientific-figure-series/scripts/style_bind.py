#!/usr/bin/env python3
"""Bind style.json tokens to annotated SVG elements; detect and repair drift.

Two modes:
  --check  report blocking deviations (exit 0 clean, 1 blocked)
  --apply  repair them in place, idempotently (exit 0 repaired, 2 refused)

Only the annotated semantic subset is bound: a node label's font size and text
colour, a node's main graphic stroke colour and width, edge/arrow colour and
width, a role-tagged title/annotation text size, the root background fill, and
the minimum content-to-canvas gap of every measured top-level unit. Titles and
annotations are recognised by the labelled role (``data-text-role`` or an
``id`` of ``title``/``annotation``), never by guessing a font size. The
background colour is resolved from ``layout.background`` through palette keys,
hex values or a small CSS-name map. Paint values of ``none`` or ``url(#...)``
are exemptions; a missing or unresolvable ``layout.margin`` /
``layout.background`` is skipped and recorded as an exemption instead of
failing. Untagged text outside node groups stays advisory only; icon
sub-elements inside node groups are never read or written. Files are edited in
place at the byte level, so a repair diff contains the whitelisted presentation
attributes plus, for layout repair only, a ``transform="translate(...)"`` on
the translated top-level unit.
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

WHITELIST = ("fill", "stroke", "stroke-width", "font-size", "font-family", "font-weight",
             "stroke-dasharray", "transform")
SHAPE_TAGS = {"rect", "circle", "ellipse", "polygon", "path", "polyline", "line"}
PAINT_PROPS = ("fill", "stroke")
TEXT_ROLES = ("title", "annotation")
ROLE_SIZE = {"title": "title_size", "annotation": "annotation_size"}
SKIP_TAGS = {"defs", "title", "desc", "metadata", "style", "script", "clipPath", "mask",
             "marker", "symbol", "linearGradient", "radialGradient", "pattern", "filter",
             "foreignObject"}
CSS_COLORS = {"white": "#FFFFFF", "black": "#000000", "gray": "#808080", "grey": "#808080",
              "silver": "#C0C0C0", "red": "#FF0000", "green": "#008000", "blue": "#0000FF",
              "yellow": "#FFFF00", "orange": "#FFA500", "purple": "#800080",
              "navy": "#000080", "teal": "#008080"}
LAYOUT_EPS = 1e-6
TEXT_ASCENT = 0.8
TEXT_DESCENT = 0.2
TEXT_CHAR_WIDTH = 0.6
NAME_RE = re.compile(r"[A-Za-z_:][-A-Za-z0-9_:.]*")
MARKER_RE = re.compile(r"url\(\s*['\"]?#([^)'\"]+)['\"]?\s*\)")
HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}")
TRANSFORM_RE = re.compile(r"([A-Za-z]+)\s*\(([^)]*)\)")
PATH_TOKEN_RE = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])|(-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")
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


def _resolve_background(layout, palette):
    """Resolve layout.background to a hex fill, or return (None, reason)."""
    if not isinstance(layout, dict):
        return None, "style.layout is missing or not an object"
    raw = layout.get("background")
    if raw is None or not str(raw).strip():
        return None, "style.layout.background is missing"
    value = str(raw).strip()
    if value in palette:
        candidate = str(palette[value]).strip()
        if HEX_RE.fullmatch(candidate):
            return candidate.upper(), None
        return None, "style.layout.background palette key %r is not a hex colour" % value
    if HEX_RE.fullmatch(value):
        return value.upper(), None
    named = CSS_COLORS.get(value.lower())
    if named:
        return named, None
    return None, ("style.layout.background %r cannot be resolved to a palette key, "
                  "hex colour or known CSS colour name" % value)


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
    layout = style.get("layout")
    margin = None
    margin_reason = None
    if not isinstance(layout, dict):
        margin_reason = "style.layout is missing or not an object"
    elif layout.get("margin") is None:
        margin_reason = "style.layout.margin is missing"
    else:
        margin = _num(layout.get("margin"))
        if margin is None or margin < 0:
            margin = None
            margin_reason = "style.layout.margin is not a non-negative number"
    values["margin"] = margin
    values["margin_reason"] = margin_reason
    background, background_reason = _resolve_background(layout, palette)
    values["background"] = background
    values["background_reason"] = background_reason
    return values


def _element_label(element, text):
    if element.get("id"):
        return element.get("id")
    return "<%s@line%d>" % (element.local, _line_of(text, element.start))


def _role_of(element):
    """Labelled semantic text role, never inferred from the font size."""
    role = (element.get("data-text-role") or "").strip().lower()
    if role in TEXT_ROLES:
        return role
    identifier = (element.get("id") or "").strip().lower()
    if identifier in TEXT_ROLES:
        return identifier
    return None


def _canvas(doc):
    view = doc.root.get("viewBox")
    if view:
        parts = [part for part in re.split(r"[,\s]+", view.strip()) if part]
        if len(parts) == 4:
            numbers = [_num(part) for part in parts]
            if all(number is not None for number in numbers) and numbers[2] > 0 and numbers[3] > 0:
                return {"x": numbers[0], "y": numbers[1], "w": numbers[2], "h": numbers[3]}
    width = _num(doc.root.get("width"))
    height = _num(doc.root.get("height"))
    if width and height and width > 0 and height > 0:
        return {"x": 0.0, "y": 0.0, "w": width, "h": height}
    return None


def _attr_num(element, name, default=None):
    value = _num(element.get(name))
    return default if value is None else value


def _points_box(points):
    if points is None:
        return None
    numbers = [_num(part) for part in re.split(r"[,\s]+", points.strip()) if part]
    if len(numbers) < 4 or len(numbers) % 2 or any(number is None for number in numbers):
        return None
    xs = numbers[0::2]
    ys = numbers[1::2]
    return (min(xs), min(ys), max(xs), max(ys))


def _path_points(data):
    """Conservative path points: curve control points bound the curve itself."""
    tokens = []
    for match in PATH_TOKEN_RE.finditer(data or ""):
        tokens.append(match.group(1) if match.group(1) else float(match.group(2)))
    points = []
    x = y = start_x = start_y = 0.0
    index = 0
    command = None

    def take(count):
        nonlocal index
        found = []
        while len(found) < count and index < len(tokens) and not isinstance(tokens[index], str):
            found.append(tokens[index])
            index += 1
        if len(found) < count:
            raise SvgError("path data ended early")
        return found

    while index < len(tokens):
        if isinstance(tokens[index], str):
            command = tokens[index]
            index += 1
            if command in "Zz":
                x, y = start_x, start_y
                points.append((x, y))
                command = None
                continue
        if command is None:
            raise SvgError("malformed path data")
        relative = command.islower()
        base = command.upper()
        if base == "M":
            px, py = take(2)
            if relative:
                px, py = x + px, y + py
            x, y = px, py
            start_x, start_y = x, y
            points.append((x, y))
            command = "l" if relative else "L"
        elif base == "L" or base == "T":
            px, py = take(2)
            if relative:
                px, py = x + px, y + py
            x, y = px, py
            points.append((x, y))
        elif base == "H":
            px = take(1)[0]
            x = x + px if relative else px
            points.append((x, y))
        elif base == "V":
            py = take(1)[0]
            y = y + py if relative else py
            points.append((x, y))
        elif base in ("C", "S", "Q"):
            count = {"C": 6, "S": 4, "Q": 4}[base]
            numbers = take(count)
            pairs = list(zip(numbers[0::2], numbers[1::2]))
            if relative:
                pairs = [(x + cx, y + cy) for cx, cy in pairs]
            points.extend(pairs)
            x, y = pairs[-1]
        elif base == "A":
            numbers = take(7)
            rx, ry, px, py = abs(numbers[0]), abs(numbers[1]), numbers[5], numbers[6]
            if relative:
                px, py = x + px, y + py
            x, y = px, py
            points.append((x - rx, y - ry))
            points.append((x + rx, y + ry))
        else:
            raise SvgError("unsupported path command %r" % command)
    if not points:
        raise SvgError("empty path data")
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    return (min(xs), min(ys), max(xs), max(ys))


def _shape_box(element):
    tag = element.local
    if tag == "rect":
        width = _attr_num(element, "width")
        height = _attr_num(element, "height")
        if width is None or height is None:
            return None
        x = _attr_num(element, "x", 0.0)
        y = _attr_num(element, "y", 0.0)
        return (x, y, x + width, y + height)
    if tag == "circle":
        radius = _attr_num(element, "r")
        if radius is None:
            return None
        cx = _attr_num(element, "cx", 0.0)
        cy = _attr_num(element, "cy", 0.0)
        return (cx - radius, cy - radius, cx + radius, cy + radius)
    if tag == "ellipse":
        rx = _attr_num(element, "rx")
        ry = _attr_num(element, "ry")
        if rx is None or ry is None:
            return None
        cx = _attr_num(element, "cx", 0.0)
        cy = _attr_num(element, "cy", 0.0)
        return (cx - rx, cy - ry, cx + rx, cy + ry)
    if tag == "line":
        x1, y1 = _attr_num(element, "x1", 0.0), _attr_num(element, "y1", 0.0)
        x2, y2 = _attr_num(element, "x2", 0.0), _attr_num(element, "y2", 0.0)
        return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    if tag in ("polygon", "polyline"):
        return _points_box(element.get("points"))
    if tag == "path":
        return _path_points(element.get("d"))
    return None


def _text_box(element, text):
    """Estimate a text box: 0.8/0.2 em ascent/descent, 0.6 em average glyph width."""
    size = _num(_effective(element, "font-size"))
    if size is None or size <= 0:
        raise SvgError("text %s has no resolvable font-size" % _element_label(element, text))
    x = _attr_num(element, "x", 0.0)
    y = _attr_num(element, "y", 0.0)
    content = _content(element, text)
    width = TEXT_CHAR_WIDTH * size * len(content)
    anchor = (element.get("text-anchor") or "start").strip().lower()
    if anchor == "middle":
        left = x - width / 2.0
    elif anchor == "end":
        left = x - width
    else:
        left = x
    return (left, y - TEXT_ASCENT * size, left + width, y + TEXT_DESCENT * size)


def _translation_of(value):
    """Return (dx, dy) when a transform list is only translate(), else None."""
    if value is None:
        return 0.0, 0.0
    rest = value.strip()
    if not rest:
        return 0.0, 0.0
    dx = dy = 0.0
    position = 0
    while position < len(rest):
        match = TRANSFORM_RE.match(rest, position)
        if not match:
            if rest[position:].strip():
                return None
            break
        name = match.group(1).lower()
        numbers = [_num(part) for part in re.split(r"[,\s]+", match.group(2).strip()) if part]
        if any(number is None for number in numbers):
            return None
        if name == "translate" and len(numbers) in (1, 2):
            dx += numbers[0]
            dy += numbers[1] if len(numbers) == 2 else 0.0
        else:
            return None
        position = match.end()
        while position < len(rest) and rest[position] in WS:
            position += 1
    return dx, dy


def _unsupported_transform(element):
    return _translation_of(element.get("transform")) is None


def _unit_bounds(unit, text):
    """Union box of a top-level unit, translated by its own translate() list."""
    offset = _translation_of(unit.get("transform"))
    if offset is None:
        return None
    members = [unit] + list(unit.descendants()) if unit.local == "g" else [unit]
    boxes = []
    for element in members:
        if element.local in SKIP_TAGS:
            continue
        if any(ancestor.local in SKIP_TAGS for ancestor in _ancestors(element)):
            continue
        if element.local == "text":
            box = _text_box(element, text)
        elif element.local in SHAPE_TAGS:
            box = _shape_box(element)
        else:
            box = None
        if box is not None:
            boxes.append(box)
    if not boxes:
        return None
    dx, dy = offset
    return (min(box[0] for box in boxes) + dx, min(box[1] for box in boxes) + dy,
            max(box[2] for box in boxes) + dx, max(box[3] for box in boxes) + dy)


def _background_element(doc):
    canvas = _canvas(doc)
    for child in doc.root.children:
        if child.local != "rect":
            continue
        if (child.get("data-role") or "").strip().lower() == "background":
            return child
        if (child.get("id") or "").strip().lower() == "background":
            return child
    if canvas is None:
        return None
    for child in doc.root.children:
        if child.local != "rect":
            continue
        box = _shape_box(child)
        if box is None:
            continue
        if (box[0] <= canvas["x"] + LAYOUT_EPS and box[1] <= canvas["y"] + LAYOUT_EPS
                and box[2] >= canvas["x"] + canvas["w"] - LAYOUT_EPS
                and box[3] >= canvas["y"] + canvas["h"] - LAYOUT_EPS):
            return child
    return None


def _top_level_units(doc, background):
    units = []
    for child in doc.root.children:
        if child is background or child.local in SKIP_TAGS:
            continue
        if child.local == "g":
            units.append(child)
        elif child.local == "text":
            if _role_of(child):
                units.append(child)
        elif child.local in SHAPE_TAGS:
            units.append(child)
    return units


def _margin_plan(doc, tokens, figure_id, text, background):
    """Compute the margin target and the translations a repair would need."""
    exemptions = []
    margin = tokens.get("margin")
    if margin is None:
        exemptions.append({"figure_id": figure_id, "element": "svg",
                           "attribute": "layout.margin",
                           "reason": tokens.get("margin_reason") or "layout.margin unavailable"})
        return None, [], exemptions
    canvas = _canvas(doc)
    if canvas is None:
        exemptions.append({"figure_id": figure_id, "element": "svg",
                           "attribute": "layout.margin",
                           "reason": "canvas size is not declared by viewBox or width/height"})
        return None, [], exemptions
    left_edge = canvas["x"]
    top_edge = canvas["y"]
    right_edge = canvas["x"] + canvas["w"]
    bottom_edge = canvas["y"] + canvas["h"]
    deviations = []
    details = []
    translations = []
    measured = 0
    for unit in _top_level_units(doc, background):
        label = _element_label(unit, text)
        if _unsupported_transform(unit):
            exemptions.append({"figure_id": figure_id, "element": label,
                               "attribute": "layout.margin",
                               "reason": "unit carries a transform that is not a pure translate()"})
            continue
        try:
            box = _unit_bounds(unit, text)
        except SvgError as exc:
            exemptions.append({"figure_id": figure_id, "element": label,
                               "attribute": "layout.margin",
                               "reason": "geometry not measurable: %s" % exc})
            continue
        if box is None:
            exemptions.append({"figure_id": figure_id, "element": label,
                               "attribute": "layout.margin",
                               "reason": "unit has no measurable visible content"})
            continue
        width = box[2] - box[0]
        height = box[3] - box[1]
        if width > canvas["w"] - 2 * margin + LAYOUT_EPS or height > canvas["h"] - 2 * margin + LAYOUT_EPS:
            exemptions.append({"figure_id": figure_id, "element": label,
                               "attribute": "layout.margin",
                               "reason": "unit is larger than the canvas minus two margins"})
            continue
        measured += 1
        gaps = {"left": box[0] - left_edge, "top": box[1] - top_edge,
                "right": right_edge - box[2], "bottom": bottom_edge - box[3]}
        if min(gaps.values()) >= margin - LAYOUT_EPS:
            continue
        dx = dy = 0.0
        if gaps["left"] < margin - LAYOUT_EPS:
            dx = margin - gaps["left"]
        elif gaps["right"] < margin - LAYOUT_EPS:
            dx = -(margin - gaps["right"])
        if gaps["top"] < margin - LAYOUT_EPS:
            dy = margin - gaps["top"]
        elif gaps["bottom"] < margin - LAYOUT_EPS:
            dy = -(margin - gaps["bottom"])
        worst = min(gaps, key=lambda name: gaps[name])
        deviations.append({"attribute": "margin:" + label, "expected": _num_str(margin),
                           "actual": "min gap %s=%s" % (worst, _num_str(gaps[worst]))})
        details.append("%s %s gap %s < %s" % (label, worst, _num_str(gaps[worst]), _num_str(margin)))
        after = {name: gaps[name] + (dx if name in ("left", "right") else dy) for name in gaps}
        translations.append({"unit": label, "element": unit,
                             "dx": dx, "dy": dy, "before": gaps, "after": after})
    if not measured and not deviations:
        exemptions.append({"figure_id": figure_id, "element": "svg",
                           "attribute": "layout.margin",
                           "reason": "no top-level unit with measurable visible content"})
        return None, [], exemptions
    target = {"id": "style_bind:%s:margin" % figure_id, "figure_id": figure_id,
              "binding": "margin", "element": "top-level units", "items": [],
              "deviations": deviations, "units_measured": measured}
    return target, translations, exemptions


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
        if any(ancestor.local in SKIP_TAGS for ancestor in _ancestors(element)):
            continue
        role = _role_of(element)
        if role:
            identifier = element.get("id") or "%s@line%d" % (role, _line_of(text, element.start))
            role_target = _target(targets, "style_bind:%s:%s" % (figure_id, identifier),
                                  role, element, text)
            role_target["items"].append({"element": element, "prop": "font-size",
                                         "expected": tokens[ROLE_SIZE[role]]})
            continue
        size = _effective(element, "font-size")
        if size is not None and _num(size) not in allowed_sizes:
            _note(advisories, figure_id, element,
                  "text outside node groups uses font-size %s (advisory only)" % size, text)
    background = _background_element(doc)
    if background is None:
        exemptions.append({"figure_id": figure_id, "element": "svg",
                           "attribute": "layout.background",
                           "reason": "no root background rect found; background not bound"})
    elif tokens.get("background") is None:
        exemptions.append({"figure_id": figure_id, "element": _element_label(background, text),
                           "attribute": "layout.background",
                           "reason": tokens.get("background_reason") or "layout.background unavailable"})
    elif _exempt_paint(_effective(background, "fill")):
        exemptions.append({"figure_id": figure_id, "element": _element_label(background, text),
                           "attribute": "fill", "value": _effective(background, "fill"),
                           "reason": "paint is none or url(#...)"})
    else:
        background_target = _target(targets, "style_bind:%s:background" % figure_id,
                                    "background", background, text)
        background_target["items"].append({"element": background, "prop": "fill",
                                           "expected": tokens["background"]})
    margin_target, _translations, margin_exemptions = _margin_plan(
        doc, tokens, figure_id, text, background)
    exemptions.extend(margin_exemptions)
    if margin_target is not None:
        targets[margin_target["id"]] = margin_target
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
        if target["ok"] or target["binding"] == "margin":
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


def _translation_edits(translations, text, figure_id):
    """Whole-unit translation edits; relative positions inside the unit are untouched."""
    edits = []
    changes = []
    for item in translations:
        element = item["element"]
        if "transform" not in WHITELIST:
            raise SvgError("refusing to write non-whitelisted property transform")
        value = "translate(%s, %s)" % (_num_str(item["dx"]), _num_str(item["dy"]))
        attr = element.attrs.get("transform")
        if attr is not None and attr.value is not None:
            if item["dx"] == 0 and item["dy"] == 0:
                continue
            before = attr.value
            edits.append((attr.vstart, attr.vend, value + " " + attr.value, 0))
            location = "attribute"
        elif attr is not None:
            raise SvgError("transform attribute has no value; refusing to edit")
        else:
            before = None
            edits.append((element.insert_at, element.insert_at,
                          ' transform="%s"' % xml_escape(value, {'"': "&quot;"}), 0))
            location = "added-attribute"
        changes.append({"figure_id": figure_id, "target": "style_bind:%s:margin" % figure_id,
                        "element": item["unit"], "binding": "margin",
                        "attributes": [{"name": "transform", "before": before, "after": value,
                                        "location": location,
                                        "line": _line_of(text, element.start)}],
                        "margin": {"before": item["before"], "after": item["after"],
                                   "translate": {"dx": item["dx"], "dy": item["dy"]}}})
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
            repaired = _apply_edits(text, edits) if edits else text
            margin_blocked = any(not target["ok"] and target["binding"] == "margin"
                                 for target in result["targets"])
            if margin_blocked:
                try:
                    repaired_doc = parse_svg(repaired)
                    repaired_background = _background_element(repaired_doc)
                    _target_after, translations, _exempt = _margin_plan(
                        repaired_doc, tokens, figure_id, repaired, repaired_background)
                    translation_edits, translation_changes = _translation_edits(
                        translations, repaired, figure_id)
                except SvgError as exc:
                    errors.append("figure %s: margin repair refused: %s" % (figure_id, exc))
                    continue
                if translation_edits:
                    repaired = _apply_edits(repaired, translation_edits)
                    changes.extend(translation_changes)
            if changes:
                pending.append((Path(path), repaired, bom, changes))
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
    binding_counts = {}
    for target in report["targets"]:
        binding_counts[target["binding"]] = binding_counts.get(target["binding"], 0) + 1
    report["summary"] = {"figures": len({target["figure_id"] for target in report["targets"]}),
                         "targets": len(report["targets"]), "blockers": len(report["blockers"]),
                         "advisories": len(report["advisories"]),
                         "exemptions": len(report["exemptions"]),
                         "changes": len(report["changes"]),
                         "bindings": binding_counts}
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
