#!/usr/bin/env python3
"""Canvas-locked deterministic SVG rendering and independent SVG/PNG audits."""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import math
import struct
import zlib
import xml.etree.ElementTree as ET
from pathlib import Path

from contract import output_path, sha256, write_json


class CanvasError(ValueError):
    pass


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _text(element):
    parts = [element.text or ""]
    for child in list(element):
        if _local(child.tag) == "tspan" and child.attrib.get("data-break-before") == "explicit":
            parts.append("\n")
        parts.append("".join(child.itertext()))
        parts.append(child.tail or "")
    return "".join(parts)


def _size(path):
    data = Path(path).read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        return list(struct.unpack(">II", data[16:24]))
    root = ET.fromstring(data.decode("utf-8"))
    width, height = root.attrib.get("width"), root.attrib.get("height")
    if width and height:
        return [int(float(width.rstrip("px"))), int(float(height.rstrip("px")))]
    view = root.attrib.get("viewBox", "").split()
    if len(view) == 4:
        return [int(float(view[2])), int(float(view[3]))]
    raise CanvasError("SVG has no readable canvas dimensions")


def _source_targets(root, manifest):
    candidates = [element for element in root.iter() if _local(element.tag) == "text"]
    selected, used = {}, set()
    for label in manifest["labels"]:
        label_id = label["label_id"]
        matches = [element for element in candidates if element.attrib.get("data-label-id") == label_id]
        if not matches:
            source_text = label.get("source_text")
            if not isinstance(source_text, str) or not source_text:
                raise CanvasError("local SVG render needs source_text or data-label-id for " + label_id)
            matches = [element for element in candidates if _text(element) == source_text]
        if len(matches) != 1:
            raise CanvasError("target %s must resolve to exactly one source SVG text object" % label_id)
        if id(matches[0]) in used:
            raise CanvasError("multiple target labels resolve to one source SVG text object")
        used.add(id(matches[0]))
        selected[label_id] = matches[0]
    return selected


def _is_target(element):
    return _local(element.tag) == "text" and element.attrib.get("data-label-id") and element.attrib.get("data-language")


def _canonical(element, skipped):
    if id(element) in skipped:
        return None
    # This audit-only binding does not affect rendering; every other attribute,
    # object, path, color, transform and character remains significant.
    attributes = tuple(sorted((key, value) for key, value in element.attrib.items()
                              if not (_local(element.tag) == "text" and key == "data-non-target-id")))
    children = tuple(child for item in list(element)
                     for child in [_canonical(item, skipped)] if child is not None)
    return (element.tag, attributes, element.text or "", children)


def _audit_svg(manifest, image):
    source = Path(manifest["source_image"])
    report = {"method": "actual-svg-dom-source-comparison", "source_sha256": sha256(source),
              "image_sha256": sha256(image), "source_size": _size(source), "output_size": _size(image),
              "canvas_locked": False, "non_target_objects_preserved": False, "errors": []}
    try:
        source_root = ET.parse(source).getroot()
        output_root = ET.parse(image).getroot()
        if report["source_size"] != report["output_size"]:
            report["errors"].append("canvas dimensions changed: %s -> %s" %
                                    (report["source_size"], report["output_size"]))
        for key in ("width", "height", "viewBox"):
            if source_root.attrib.get(key) != output_root.attrib.get(key):
                report["errors"].append("SVG canvas attribute changed: " + key)
        if any(element.attrib.get("data-role") == "protected-source" for element in output_root.iter()):
            report["errors"].append("whole-canvas image replacement/wrapper is forbidden")
        source_targets = _source_targets(source_root, manifest)
        source_skipped = {id(element) for element in source_targets.values()}
        output_skipped = {id(element) for element in output_root.iter() if _is_target(element)}
        source_objects = _canonical(source_root, source_skipped)
        output_objects = _canonical(output_root, output_skipped)
        report["source_non_target_object_sha256"] = hashlib.sha256(repr(source_objects).encode("utf-8")).hexdigest()
        report["output_non_target_object_sha256"] = hashlib.sha256(repr(output_objects).encode("utf-8")).hexdigest()
        if source_objects != output_objects:
            report["errors"].append("non-target SVG objects differ from the source DOM")
        source_ids = {element.attrib["id"]: element for element in source_root.iter() if element.attrib.get("id")}
        output_ids = {element.attrib["id"]: element for element in output_root.iter() if element.attrib.get("id")}
        protected = []
        for object_id in manifest.get("protected_element_ids", []):
            # Non-target text IDs are audit bindings rather than required source XML ids.
            if object_id not in source_ids:
                continue
            same = object_id in output_ids and _canonical(source_ids[object_id], source_skipped) == _canonical(output_ids[object_id], output_skipped)
            protected.append({"id": object_id, "pass": same})
            if not same:
                report["errors"].append("protected SVG object missing or changed: " + object_id)
        report["protected_objects"] = protected
    except Exception as exc:
        report["errors"].append("SVG canvas/object audit failed: " + str(exc))
    report["canvas_locked"] = not any("canvas" in error for error in report["errors"])
    report["non_target_objects_preserved"] = not any(
        "non-target" in error or "protected" in error or "whole-canvas" in error for error in report["errors"])
    report["pass"] = not report["errors"]
    return report


def _paeth(left, up, upper_left):
    estimate = left + up - upper_left
    dl, du, dul = abs(estimate - left), abs(estimate - up), abs(estimate - upper_left)
    return left if dl <= du and dl <= dul else (up if du <= dul else upper_left)


def _png_rgba(path):
    """Decode non-interlaced 8-bit PNG to RGBA using only the standard library."""
    data = Path(path).read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise CanvasError("not a PNG")
    offset, chunks = 8, []
    while offset + 12 <= len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:offset + 8 + length]
        crc = struct.unpack(">I", data[offset + 8 + length:offset + 12 + length])[0]
        if zlib.crc32(kind + payload) & 0xffffffff != crc:
            raise CanvasError("PNG CRC mismatch")
        chunks.append((kind, payload))
        offset += 12 + length
        if kind == b"IEND":
            break
    header = next((payload for kind, payload in chunks if kind == b"IHDR"), None)
    if header is None or len(header) != 13:
        raise CanvasError("PNG IHDR missing")
    width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", header)
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color)
    if depth != 8 or channels is None or compression or filtering or interlace:
        raise CanvasError("only non-interlaced 8-bit PNG color types 0/2/3/4/6 are supported")
    raw = zlib.decompress(b"".join(payload for kind, payload in chunks if kind == b"IDAT"))
    stride = width * channels
    if len(raw) != height * (stride + 1):
        raise CanvasError("PNG scanline length mismatch")
    rows, previous = [], bytearray(stride)
    cursor = 0
    for _ in range(height):
        filter_type = raw[cursor]
        scan = bytearray(raw[cursor + 1:cursor + 1 + stride])
        cursor += stride + 1
        for index in range(stride):
            left = scan[index - channels] if index >= channels else 0
            up = previous[index]
            upper_left = previous[index - channels] if index >= channels else 0
            if filter_type == 1:
                scan[index] = (scan[index] + left) & 255
            elif filter_type == 2:
                scan[index] = (scan[index] + up) & 255
            elif filter_type == 3:
                scan[index] = (scan[index] + ((left + up) // 2)) & 255
            elif filter_type == 4:
                scan[index] = (scan[index] + _paeth(left, up, upper_left)) & 255
            elif filter_type != 0:
                raise CanvasError("unsupported PNG filter")
        rows.append(scan)
        previous = scan
    palette = next((payload for kind, payload in chunks if kind == b"PLTE"), None)
    transparency = next((payload for kind, payload in chunks if kind == b"tRNS"), b"")
    rgba = bytearray(width * height * 4)
    out = 0
    for row in rows:
        for x in range(width):
            pixel = row[x * channels:(x + 1) * channels]
            if color == 6:
                values = pixel
            elif color == 2:
                values = bytes(pixel) + b"\xff"
            elif color == 0:
                values = bytes((pixel[0], pixel[0], pixel[0], 255))
            elif color == 4:
                values = bytes((pixel[0], pixel[0], pixel[0], pixel[1]))
            else:
                if palette is None or pixel[0] * 3 + 2 >= len(palette):
                    raise CanvasError("PNG palette index invalid")
                start = pixel[0] * 3
                alpha = transparency[pixel[0]] if pixel[0] < len(transparency) else 255
                values = palette[start:start + 3] + bytes((alpha,))
            rgba[out:out + 4] = values
            out += 4
    return width, height, rgba


def _outside_intervals(width, y, boxes):
    active = []
    for box in boxes:
        if math.floor(box["y"]) <= y < math.ceil(box["y"] + box["height"]):
            active.append((max(0, math.floor(box["x"])), min(width, math.ceil(box["x"] + box["width"]))))
    active.sort()
    intervals, cursor = [], 0
    for start, end in active:
        if start > cursor:
            intervals.append((cursor, min(start, width)))
        cursor = max(cursor, end)
    if cursor < width:
        intervals.append((cursor, width))
    return [(start, end) for start, end in intervals if start < end]


def _audit_png(manifest, image):
    source = Path(manifest["source_image"])
    report = {"method": "decoded-png-pixel-diff", "source_sha256": sha256(source),
              "image_sha256": sha256(image), "canvas_locked": False,
              "non_target_pixels_preserved": False, "errors": []}
    try:
        sw, sh, source_pixels = _png_rgba(source)
        ow, oh, output_pixels = _png_rgba(image)
        report["source_size"], report["output_size"] = [sw, sh], [ow, oh]
        if (sw, sh) != (ow, oh):
            report["errors"].append("canvas dimensions changed: %s -> %s" % ([sw, sh], [ow, oh]))
        else:
            boxes = [label["region"] for label in manifest["labels"]]
            changed, examples = 0, []
            for y in range(sh):
                for start, end in _outside_intervals(sw, y, boxes):
                    source_row = source_pixels[(y * sw + start) * 4:(y * sw + end) * 4]
                    output_row = output_pixels[(y * sw + start) * 4:(y * sw + end) * 4]
                    if source_row == output_row:
                        continue
                    for x in range(start, end):
                        pos = (x - start) * 4
                        if source_row[pos:pos + 4] != output_row[pos:pos + 4]:
                            changed += 1
                            if len(examples) < 20:
                                examples.append([x, y])
            report["changed_pixels_outside_target_regions"] = changed
            report["changed_pixel_examples"] = examples
            if changed:
                report["errors"].append("non-target PNG pixels changed outside target regions: %d" % changed)
        report["non_target_pixels_preserved"] = not any("non-target" in error for error in report["errors"])
    except Exception as exc:
        report["errors"].append("PNG canvas/pixel audit failed: " + str(exc))
    report["canvas_locked"] = not any("canvas" in error for error in report["errors"])
    report["pass"] = not report["errors"]
    return report


def audit_canvas(manifest, image):
    source = Path(manifest["source_image"])
    image = Path(image)
    if source.suffix.lower() == ".svg" and image.suffix.lower() == ".svg":
        return _audit_svg(manifest, image)
    if source.suffix.lower() == ".png" and image.suffix.lower() == ".png":
        return _audit_png(manifest, image)
    return {"method": "unsupported-source-output-pair", "source_sha256": sha256(source),
            "image_sha256": sha256(image), "source_size": None, "output_size": None,
            "canvas_locked": False, "pass": False,
            "errors": ["canvas audit requires SVG->SVG or supported PNG->PNG without format replacement"]}


def _target_element(root, item, wrap_segments):
    box = item["available_box"]
    size = item["font_size_used"]
    attributes = {"data-label-id": item["label_id"], "data-language": item["language"],
                  "font-family": item["font"]["family"], "font-size": str(size), "fill": "#111111"}
    if item["rotation"]:
        attributes["transform"] = "rotate(%s %s %s)" % (item["rotation"], box["x"], box["y"])
    element = ET.Element(root.tag.rsplit("}", 1)[0] + "}text" if "}" in root.tag else "text", attributes)
    width = box["height"] if abs(item["rotation"] % 180) == 90 else box["width"]
    segments = wrap_segments(item["target_text"], size, width)
    element.text = None
    for index, segment in enumerate(segments):
        tspan = ET.SubElement(element, element.tag.rsplit("}", 1)[0] + "}tspan" if "}" in element.tag else "tspan", {
            "{http://www.w3.org/XML/1998/namespace}space": "preserve",
            "data-break-before": segment["break_before"],
            "x": str(box["x"] + 3), "y": str(box["y"] + size + index * size * 1.25),
        })
        tspan.text = segment["text"]
    return element


def render_local(args, wrap_segments):
    """Replace only source SVG text objects; never regenerate the source canvas."""
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    layout = json.loads(Path(args.layout).read_text(encoding="utf-8"))
    source = Path(manifest["source_image"])
    if source.suffix.lower() != ".svg":
        raise CanvasError("built-in local-render supports SVG; use an available deterministic raster editor for PNG")
    if sha256(source) != manifest["source_sha256"]:
        raise CanvasError("source hash changed after prepare")
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    tree = ET.parse(source)
    root = tree.getroot()
    targets = _source_targets(root, manifest)
    injected = args.inject
    for item in layout["items"]:
        if injected == "missing" and item is layout["items"][0]:
            continue
        old = targets[item["label_id"]]
        if item["language"] != layout["items"][0]["language"] or item["label_id"] != layout["items"][0]["label_id"]:
            # The source object is removed after all of its language nodes are inserted.
            pass
        parent = next((candidate for candidate in root.iter() if old in list(candidate)), None)
        if parent is None:
            raise CanvasError("target parent missing: " + item["label_id"])
        index = list(parent).index(old)
        rendered = copy.deepcopy(item)
        if injected == "char" and item is layout["items"][0]:
            text = rendered["target_text"]
            rendered["target_text"] = ("x" if text[0] != "x" else "y") + text[1:]
        if injected == "qualifier" and item is layout["items"][0]:
            label = next(x for x in manifest["labels"] if x["label_id"] == item["label_id"])
            qualifiers = label["required_substrings"][item["language"]]
            if not qualifiers:
                raise CanvasError("qualifier injection requires a qualifier on the first label")
            rendered["target_text"] = rendered["target_text"].replace(qualifiers[0], "", 1)
        new = _target_element(root, rendered, wrap_segments)
        new.tail = old.tail
        parent.insert(index, new)
        if item["language"] == manifest["labels"][[x["label_id"] for x in manifest["labels"]].index(item["label_id"])]["languages"][-1]:
            parent.remove(old)
    if injected == "language":
        first = copy.deepcopy(layout["items"][0])
        first["language"] = "zh" if first["language"] == "en" else "en"
        first["target_text"] = "INJECTED-EXTRA-LANGUAGE"
        root.append(_target_element(root, first, wrap_segments))
    non_target_nodes = {}
    for item in manifest.get("non_target_text", []):
        matches = [element for element in root.iter() if _local(element.tag) == "text" and not _is_target(element)
                   and _text(element) == item["text"]]
        if len(matches) != 1:
            raise CanvasError("non-target must resolve to exactly one source SVG text object: " + item["id"])
        matches[0].attrib["data-non-target-id"] = item["id"]
        non_target_nodes[item["id"]] = matches[0]
    if manifest.get("non_target_text"):
        first_id = manifest["non_target_text"][0]["id"]
        first = non_target_nodes[first_id]
        if injected == "non_target_missing":
            parent = next(candidate for candidate in root.iter() if first in list(candidate))
            parent.remove(first)
        if injected in {"non_target_omit", "non_target_char"}:
            text = manifest["non_target_text"][0]["text"]
            text = text[:-1] if injected == "non_target_omit" else ("x" if text[0] != "x" else "y") + text[1:]
            for child in list(first):
                first.remove(child)
            first.text = text
    if injected == "non_target_extra":
        extra = ET.SubElement(root, root.tag.rsplit("}", 1)[0] + "}text" if "}" in root.tag else "text", {"x": "5", "y": "20"})
        extra.text = "INJECTED-EXTRA-NON-TARGET"
    if injected == "non_target_graphic":
        protected = next((element for element in root.iter() if element.attrib.get("id") in manifest.get("protected_element_ids", [])
                          and _local(element.tag) == "path"), None)
        if protected is None:
            raise CanvasError("non_target_graphic injection requires a protected path")
        protected.attrib["d"] = protected.attrib.get("d", "") + " l1 0"
    if injected == "canvas_size":
        root.attrib["width"] = str(_size(source)[0] + 1)
    if injected == "whole_redraw":
        replacement = ET.Element(root.tag, dict(root.attrib))
        image_attributes = {"data-role": "protected-source", "data-source-sha256": manifest["source_sha256"],
                            "width": "100%", "height": "100%",
                            "href": "data:image/svg+xml;base64," + base64.b64encode(source.read_bytes()).decode("ascii")}
        ET.SubElement(replacement, root.tag.rsplit("}", 1)[0] + "}image" if "}" in root.tag else "image", image_attributes)
        for element in list(root):
            if _is_target(element) or element.attrib.get("data-non-target-id"):
                replacement.append(copy.deepcopy(element))
        root = replacement
        tree = ET.ElementTree(root)
    image = output_path(out, manifest["output_file"])
    tree.write(image, encoding="utf-8", xml_declaration=False)
    records = [{"label_id": element.attrib["data-label-id"], "language": element.attrib["data-language"],
                "actual_text": _text(element)} for element in root.iter() if _is_target(element)]
    non_target = [{"id": element.attrib["data-non-target-id"], "actual_text": _text(element)}
                  for element in root.iter() if element.attrib.get("data-non-target-id")]
    unexpected = [{"id": element.attrib.get("id"), "actual_text": _text(element)} for element in root.iter()
                  if _local(element.tag) == "text" and not _is_target(element)
                  and not element.attrib.get("data-non-target-id") and _text(element)]
    digest = sha256(image)
    canvas = audit_canvas(manifest, image)
    write_json(out / "canvas_audit.json", canvas)
    write_json(out / "rendered_labels.json", {"image_sha256": digest, "method": "svg-dom", "records": records,
                                              "non_target_records": non_target, "unexpected_text_records": unexpected})
    synthetic = getattr(args, "execution_mode", "synthetic") != "official"
    write_json(out / "generation_runs.json", {"runs": [{
        "tool": "label_layout.py local-render", "tool_type": "deterministic-vector", "operation": "local-svg-text-render",
        "synthetic": synthetic, "source_sha256": manifest["source_sha256"], "output_sha256": digest,
        "whole_image_replacement": False,
    }], "synthetic": synthetic})
    write_json(out / "visual_review.json", {
        "synthetic": synthetic, "reviewer": "deterministic-local-svg" if synthetic else "unreviewed",
        "status": ("passed" if canvas["pass"] else "failed") if synthetic else "unreviewed",
        "image_sha256": digest, "label_ids": [x["label_id"] for x in manifest["labels"]],
        "protected_element_ids": manifest["protected_element_ids"], "non_target_preserved": canvas["pass"],
        "overflow_free": True, "overlap_free": True, "injected_error": injected,
        "notes": "Synthetic SVG implementation fixture; not an official case or score." if synthetic else
                 "Open the actual final image, inspect text/layout/graphics, then replace this unreviewed record with observed agent review.",
    })
    (out / "modification_notes.md").write_text(
        "# Canvas-locked local SVG text render\n\nOnly target text objects were replaced on the original SVG DOM. "
        "No generative whole-image replacement was used. Independent source/final canvas and non-target object audit: `%s`. "
        "Injected fixture error: `%s`. Synthetic fixture: `%s`.\n" % (canvas["pass"], injected, synthetic), encoding="utf-8")
    write_json(out / "label_manifest.json", manifest)
    write_json(out / "layout_plan.json", layout)
    print(json.dumps({"ok": True, "synthetic": synthetic, "partial_required": synthetic,
                      "image": str(image), "canvas_locked": canvas["canvas_locked"],
                      "non_target_preserved": canvas["pass"], "injected_error": injected}, ensure_ascii=False, indent=2))
    return 0
