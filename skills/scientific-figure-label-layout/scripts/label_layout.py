#!/usr/bin/env python3
"""Prepare, canvas-lock locally render, and validate exact figure label edits.

The v1 per-label contract and v2 SVG path are unchanged. The only v3 intervention
is deterministic local-font text drawing inside explicit raster target boxes.
Every final image must pass an independent canvas, color-mode, and non-target audit.
"""
from __future__ import annotations

import argparse
import base64
import copy
import json
import re
import struct
import sys
import unicodedata
import zlib
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
from contract import (ContractError, case_id, deep_find, get_dotted, load_json,
                      output_contract, output_path, parse_overrides,
                      required_artifacts, required_fields, safe_relative,
                      set_dotted, sha256, write_json)
from canvas_lock import audit_canvas, render_local


def local_render(args):
    return render_local(args, _wrap_segments)


class LabelError(ValueError):
    pass


LANGUAGE_ALIASES = {
    "en": "en", "eng": "en", "english": "en", "英文": "en", "英语": "en",
    "zh": "zh", "zh-cn": "zh", "chinese": "zh", "中文": "zh", "汉语": "zh",
    "bilingual": "bilingual", "zh-en": "bilingual", "en-zh": "bilingual",
    "中英双语": "bilingual", "双语": "bilingual",
}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
AUTHORITATIVE_FIELDS = {
    "case_id", "status", "image_file", "outputs", "label_audit", "visual_review",
    "generation_runs", "qa_report", "synthetic", "gate_enabled", "limitations", "errors",
    "canvas_audit", "canvas_locked",
}


def language(value):
    key = str(value).strip().lower()
    if key not in LANGUAGE_ALIASES:
        raise LabelError("unsupported output language: " + str(value))
    return LANGUAGE_ALIASES[key]


def languages(value):
    normalized = language(value)
    return ["en", "zh"] if normalized == "bilingual" else [normalized]


def _first(mapping, keys, default=None):
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return default


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise LabelError(name + " must be numeric")
    return float(value)


def _region(value, label_id):
    if isinstance(value, list) and len(value) == 4:
        value = dict(zip(("x", "y", "width", "height"), value))
    if not isinstance(value, dict):
        raise LabelError("label " + label_id + " requires region x/y/width/height")
    result = {key: _number(value.get(key), "label " + label_id + " region " + key)
              for key in ("x", "y", "width", "height")}
    if result["width"] <= 0 or result["height"] <= 0 or min(result["x"], result["y"]) < 0:
        raise LabelError("label " + label_id + " has an invalid region")
    return result


def _source(case, input_dir):
    value = deep_find(case, {"source_image", "input_image", "original_image", "image_path"})
    if not isinstance(value, str) or not value:
        raise LabelError("source_image is required")
    root = Path(input_dir).resolve()
    path = Path(value)
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    if path != root and root not in path.parents:
        raise LabelError("source_image escapes input directory")
    if not path.is_file() or path.stat().st_size == 0:
        raise LabelError("source_image is missing or empty: " + value)
    if path.suffix.lower() not in IMAGE_EXTENSIONS:
        raise LabelError("unsupported source image extension: " + path.suffix)
    return path


def _local_font(value, input_dir, label_id):
    """Resolve an explicitly supplied local font; never download or substitute one."""
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise LabelError("label " + label_id + " font path must be a nonempty string")
    path = Path(value)
    if not path.is_absolute():
        path = Path(input_dir) / path
    path = path.resolve()
    if not path.is_file() or path.stat().st_size == 0:
        raise LabelError("label " + label_id + " local font is missing or empty: " + value)
    if path.suffix.lower() not in {".ttf", ".otf", ".ttc"}:
        raise LabelError("label " + label_id + " local font must be TTF, OTF, or TTC")
    return str(path)


def _image_size(path):
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        return list(struct.unpack(">II", data[16:24]))
    if path.suffix.lower() == ".svg":
        root = ET.fromstring(data.decode("utf-8"))
        width, height = root.attrib.get("width"), root.attrib.get("height")
        if width and height:
            return [int(float(re.sub(r"[^0-9.+-]", "", width))),
                    int(float(re.sub(r"[^0-9.+-]", "", height)))]
        view = root.attrib.get("viewBox", "").split()
        if len(view) == 4:
            return [int(float(view[2])), int(float(view[3]))]
    return None


def _target_map(value, label_id):
    if isinstance(value, str):
        return value
    if not isinstance(value, dict) or not value:
        raise LabelError("label " + label_id + " requires input-given target_text")
    out = {}
    for key, text in value.items():
        if not isinstance(text, str):
            raise LabelError("label " + label_id + " target text must be strings")
        out[language(key)] = text
    return out


def _required_substrings(item, selected, label_id):
    value = _first(item, ("required_substrings", "qualifiers"), [])
    out = {key: [] for key in selected}
    if isinstance(value, str):
        value = [value]
    if isinstance(value, list):
        if not all(isinstance(entry, str) and entry for entry in value):
            raise LabelError("label " + label_id + " qualifiers must be nonempty strings")
        for key in selected:
            out[key] = list(value)
    elif isinstance(value, dict):
        for key, entries in value.items():
            normalized = language(key)
            if normalized not in selected:
                continue
            if isinstance(entries, str):
                entries = [entries]
            if not isinstance(entries, list) or not all(isinstance(x, str) and x for x in entries):
                raise LabelError("label " + label_id + " required_substrings must be strings")
            out[normalized] = list(entries)
    else:
        raise LabelError("label " + label_id + " has invalid required_substrings")
    return out


def normalize_case(case, input_dir):
    cid = case_id(case)
    source = _source(case, input_dir)
    raw_language = deep_find(case, {"output_language", "target_language", "language_version"})
    if raw_language is None:
        raise LabelError("output_language is required; it is never inferred from prompt language")
    global_languages = languages(raw_language)
    raw_labels = deep_find(case, {"labels", "target_labels", "label_corrections", "replacements"})
    if not isinstance(raw_labels, list) or not raw_labels:
        raise LabelError("labels must be a nonempty list with explicit IDs")
    labels, items, seen_labels, seen_items = [], [], set(), set()
    for index, raw in enumerate(raw_labels, 1):
        if not isinstance(raw, dict):
            raise LabelError("label %d must be an object" % index)
        label_id = _first(raw, ("label_id", "id"))
        if not isinstance(label_id, str) or not label_id:
            raise LabelError("label %d requires an explicit label_id" % index)
        if label_id in seen_labels:
            raise LabelError("duplicate label_id: " + label_id)
        seen_labels.add(label_id)
        target = _target_map(_first(raw, ("target_text", "replacement_text", "target")), label_id)
        binding = _first(raw, ("languages", "language"))
        selected = languages(binding) if binding is not None else list(global_languages)
        if any(item not in global_languages for item in selected):
            raise LabelError("label " + label_id + " requests a language outside output_language")
        if len(set(selected)) != len(selected):
            raise LabelError("label " + label_id + " has duplicate language bindings")
        region = _region(_first(raw, ("region", "box", "bounds")), label_id)
        font = raw.get("font", {})
        if not isinstance(font, dict):
            raise LabelError("label " + label_id + " font must be an object")
        size = _number(_first(font, ("size", "font_size"), raw.get("font_size", 22)), "font size")
        minimum = _number(_first(font, ("min_size", "min_font_size"), 10), "minimum font size")
        if size <= 0 or minimum <= 0 or minimum > size:
            raise LabelError("label " + label_id + " has invalid font sizes")
        rotation = _number(raw.get("rotation", 0), "rotation")
        required = _required_substrings(raw, selected, label_id)
        record = {
            "label_id": label_id, "source_text": raw.get("source_text"),
            "languages": selected, "region": region,
            "font": {"family": str(_first(font, ("family", "font_family"), raw.get("font_family", "sans-serif"))),
                     "size": size, "min_size": minimum},
            "rotation": rotation, "background": str(raw.get("background", "#ffffff")),
            "required_substrings": required,
        }
        font_path = _local_font(_first(font, ("path", "file", "font_path"), raw.get("font_path")),
                                input_dir, label_id)
        if font_path is not None:
            # Optional raster-only field: existing SVG manifests remain byte-for-byte
            # equivalent after normalization when no local font path was supplied.
            record["font"]["path"] = font_path
            record["font"]["sha256"] = sha256(Path(font_path))
        labels.append(record)
        for lang in selected:
            text = target if isinstance(target, str) else target.get(lang)
            if text is None or text == "":
                raise LabelError("label " + label_id + " lacks target text for " + lang)
            if len(selected) > 1 and isinstance(target, str):
                raise LabelError("label " + label_id + " bilingual binding needs separate given target strings")
            for qualifier in required[lang]:
                if qualifier not in text:
                    raise LabelError("label " + label_id + " target lacks required qualifier for " + lang)
            pair = (label_id, lang)
            if pair in seen_items:
                raise LabelError("duplicate label/language binding: %s/%s" % pair)
            seen_items.add(pair)
            items.append({"label_id": label_id, "language": lang, "target_text": text})

    non_target = []
    raw_non_target = case.get("non_target_text", [])
    if not isinstance(raw_non_target, list):
        raise LabelError("non_target_text must be a list")
    for index, raw in enumerate(raw_non_target, 1):
        if not isinstance(raw, dict) or not raw.get("id") or not isinstance(raw.get("text"), str):
            raise LabelError("non_target_text %d requires id and exact text" % index)
        non_target.append({"id": str(raw["id"]), "text": raw["text"],
                           "language": language(raw["language"]) if raw.get("language") else None})
    protected = [str(x) for x in case.get("protected_elements", [])]
    protected.extend(item["id"] for item in non_target)
    protected = list(dict.fromkeys(protected))
    protected_regions = []
    for index, value in enumerate(case.get("protected_regions", []), 1):
        protected_regions.append(_region(value, "protected-%d" % index))

    contract = output_contract(case)
    output_file = _first(case, ("output_file", "file_name", "output_image"))
    if output_file is None:
        output_file = next((name for name in required_artifacts(contract)
                            if Path(name).suffix.lower() in IMAGE_EXTENSIONS), "corrected.svg")
    output_file = safe_relative(output_file)
    if Path(output_file).suffix.lower() not in IMAGE_EXTENSIONS:
        raise LabelError("output_file must be an image")
    return {
        "contract_version": "label-contract-v1", "case_id": cid,
        "output_language": language(raw_language), "languages": global_languages,
        "source_image": str(source), "source_sha256": sha256(source),
        "source_size": _image_size(source), "output_file": output_file,
        "labels": labels, "render_items": items, "non_target_text": non_target,
        "protected_element_ids": protected, "protected_regions": protected_regions,
    }


def _char_width(char, size):
    if char == "\t":
        return size * 1.32
    if unicodedata.east_asian_width(char) in {"W", "F"}:
        return size
    if char.isspace():
        return size * 0.34
    if char.isupper():
        return size * 0.66
    if char.islower():
        return size * 0.54
    return size * 0.60


def _width(text, size):
    return sum(_char_width(char, size) for char in text)


def _wrap_segments(text, size, width):
    """Return exact slices tagged with explicit input or automatic soft breaks."""
    lines = []
    paragraphs = text.split("\n")
    for paragraph_index, paragraph in enumerate(paragraphs):
        break_before = "explicit" if paragraph_index else "none"
        if paragraph == "":
            lines.append({"text": "", "break_before": break_before})
            continue
        remaining = paragraph
        while remaining:
            if _width(remaining, size) <= width:
                lines.append({"text": remaining, "break_before": break_before})
                break
            count, measured, last_space = 0, 0.0, None
            for char in remaining:
                next_width = measured + _char_width(char, size)
                if count and next_width > width:
                    break
                measured = next_width
                count += 1
                if char.isspace():
                    last_space = count
            if last_space and last_space < len(remaining):
                count = last_space
            count = max(1, min(count, len(remaining)))
            lines.append({"text": remaining[:count], "break_before": break_before})
            remaining = remaining[count:]
            break_before = "soft"
    reconstructed = "".join(("\n" if line["break_before"] == "explicit" else "") + line["text"]
                            for line in lines)
    if reconstructed != text:
        raise LabelError("internal wrapping changed target characters or explicit newlines")
    return lines


def _wrap_exact(text, size, width):
    """Return ordered slices; explicit and soft breaks remain distinguishable in _wrap_segments."""
    return [line["text"] for line in _wrap_segments(text, size, width)]


def _fit(item, label):
    region = dict(label["region"])
    selected = label["languages"]
    index = selected.index(item["language"])
    region["y"] += region["height"] * index / len(selected)
    region["height"] /= len(selected)
    rotated = abs(label["rotation"] % 180) == 90
    available_width = region["height"] if rotated else region["width"]
    available_height = region["width"] if rotated else region["height"]
    size = label["font"]["size"]
    minimum = label["font"]["min_size"]
    while True:
        lines = _wrap_exact(item["target_text"], size, available_width)
        width = max((_width(line, size) for line in lines), default=0.0)
        height = len(lines) * size * 1.25
        if width <= available_width + 1e-6 and height <= available_height + 1e-6:
            return {**item, "available_box": region, "lines": lines,
                    "font": label["font"], "font_size_used": size,
                    "rotation": label["rotation"], "background": label["background"],
                    "measured_width": round(width, 3), "measured_height": round(height, 3),
                    "measurement_method": "stdlib Unicode-width estimate; visual review still required",
                    "overflow": False}
        if size <= minimum + 1e-6:
            return {**item, "available_box": region, "lines": lines,
                    "font": label["font"], "font_size_used": size,
                    "rotation": label["rotation"], "background": label["background"],
                    "measured_width": round(width, 3), "measured_height": round(height, 3),
                    "measurement_method": "stdlib Unicode-width estimate; visual review still required",
                    "overflow": True}
        size = max(minimum, size - 1.0)


def _overlap(a, b):
    return min(a["x"] + a["width"], b["x"] + b["width"]) > max(a["x"], b["x"]) and \
           min(a["y"] + a["height"], b["y"] + b["height"]) > max(a["y"], b["y"])


def build_layout(manifest):
    by_id = {item["label_id"]: item for item in manifest["labels"]}
    items = [_fit(item, by_id[item["label_id"]]) for item in manifest["render_items"]]
    errors = []
    for item in items:
        if item["overflow"]:
            errors.append("text overflow at minimum font size: %s/%s" % (item["label_id"], item["language"]))
    for index, left in enumerate(items):
        for right in items[index + 1:]:
            if _overlap(left["available_box"], right["available_box"]):
                errors.append("label overlap: %s/%s with %s/%s" %
                              (left["label_id"], left["language"], right["label_id"], right["language"]))
    for item in items:
        for index, protected in enumerate(manifest["protected_regions"], 1):
            if _overlap(item["available_box"], protected):
                errors.append("label %s overlaps protected region %d" % (item["label_id"], index))
    if manifest.get("source_size"):
        width, height = manifest["source_size"]
        for item in items:
            box = item["available_box"]
            if box["x"] + box["width"] > width or box["y"] + box["height"] > height:
                errors.append("label outside source canvas: " + item["label_id"])
    if errors:
        raise LabelError("; ".join(errors))
    return {"case_id": manifest["case_id"], "output_file": manifest["output_file"],
            "items": items, "overflow_count": 0, "overlap_count": 0,
            "non_target_policy": "Preserve source graphics, colors, relations, and non-target text; only target regions may change."}


def _prompt(manifest, layout):
    payload = json.dumps({"labels": manifest["labels"], "render_items": manifest["render_items"],
                          "non_target_text": manifest["non_target_text"],
                          "protected_element_ids": manifest["protected_element_ids"]}, ensure_ascii=False, indent=2)
    return """Edit only the target text objects of the actual supplied source image on its locked original canvas. The following authoritative label contract is unchanged from v1; copy target_text exactly.\n\n%s\n\nOutput language: %s. Render exactly the listed label_id/language pairs and no others. Do not translate, paraphrase, correct terminology, abbreviate, remove qualifiers, or add another language. Prefer deterministic text/vector editing. Never regenerate or replace the whole image. Preserve every non-target pixel/vector object, color, text, number, unit, scientific symbol, and relation. A generative model is permitted only as an auxiliary repair strictly inside a target region when deterministic background cleanup cannot preserve the source; the final output still requires deterministic assembly and an independent canvas/non-target audit. Return the actual edited image, not advice.\n""" % (payload, manifest["output_language"])


def prepare(args):
    case = load_json(args.case)
    manifest = normalize_case(case, Path(args.input_dir))
    layout = build_layout(manifest)
    work = Path(args.work_dir)
    work.mkdir(parents=True, exist_ok=True)
    write_json(work / "label_manifest.json", manifest)
    write_json(work / "layout_plan.json", layout)
    (work / "generation_prompt.md").write_text(_prompt(manifest, layout), encoding="utf-8")
    write_json(work / "generation_request.json", {
        "case_id": manifest["case_id"], "source_image": manifest["source_image"],
        "source_sha256": manifest["source_sha256"], "output_file": manifest["output_file"],
        "prompt_file": "generation_prompt.md", "output_language": manifest["output_language"],
        "tool_contract": "Use deterministic local text/vector rendering on the locked source canvas. SVG is built in. RGB/RGBA PNG is built in when Pillow and an explicit readable local TTF/OTF/TTC font path are available; only declared target boxes may change and source color mode is preserved. JPEG is refused because ordinary re-encoding cannot guarantee unchanged non-target pixels. Reject whole-image generation/replacement. Record final deterministic tool, font/source/output hashes; validate independently checks canvas dimensions, color mode, and non-target SVG objects or PNG pixels.",
        "budget": {"max_model_requests": 64, "max_seconds": 900, "max_tokens_per_response": 16384},
    })
    print(json.dumps({"ok": True, "case_id": manifest["case_id"], "labels": len(manifest["labels"]),
                      "render_items": len(manifest["render_items"]), "languages": manifest["languages"],
                      "overflow_count": 0, "overlap_count": 0}, ensure_ascii=False, indent=2))
    return 0


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _svg_text(element):
    """Reconstruct exact text, restoring only explicitly marked tspan line breaks."""
    parts = [element.text or ""]
    for child in list(element):
        if _local(child.tag) == "tspan" and child.attrib.get("data-break-before") == "explicit":
            parts.append("\n")
        parts.append("".join(child.itertext()))
        parts.append(child.tail or "")
    return "".join(parts)


def extract_svg_labels(path):
    root = ET.parse(path).getroot()
    records = []
    for element in root.iter():
        if _local(element.tag) == "text" and element.attrib.get("data-label-id") and element.attrib.get("data-language"):
            records.append({"label_id": element.attrib["data-label-id"],
                            "language": element.attrib["data-language"],
                            "actual_text": _svg_text(element)})
    return records


def extract_svg_non_target(path, manifest):
    """Read actual non-target SVG text and retain every unclassified text node."""
    expected_ids = {item["id"] for item in manifest.get("non_target_text", [])}
    root = ET.parse(path).getroot()
    records, unexpected = [], []
    for element in root.iter():
        if _local(element.tag) != "text":
            continue
        if element.attrib.get("data-label-id") and element.attrib.get("data-language"):
            continue  # Target labels are audited only by extract_svg_labels/compare_labels.
        text = _svg_text(element)
        text_id = element.attrib.get("data-non-target-id")
        if text_id is None and element.attrib.get("id") in expected_ids:
            text_id = element.attrib.get("id")
        if text_id is not None:
            records.append({"id": text_id, "actual_text": text})
        elif text != "":
            unexpected.append({"id": element.attrib.get("id"), "actual_text": text})
    return {"records": records, "unexpected_records": unexpected}


def _mock_non_target_elements(source, manifest, injected):
    """Copy actual source SVG text nodes so non-target QA never trusts the manifest alone."""
    items = manifest.get("non_target_text", [])
    if not items:
        return []
    if source.suffix.lower() != ".svg":
        raise LabelError("SVG mock with non_target_text requires an SVG source with actual text nodes")
    root = ET.parse(source).getroot()
    candidates = [element for element in root.iter() if _local(element.tag) == "text"]
    selected, used = [], set()
    for item in items:
        by_id = [element for element in candidates
                 if item["id"] in {element.attrib.get("data-non-target-id"), element.attrib.get("id")}]
        matches = by_id or [element for element in candidates if _svg_text(element) == item["text"]]
        if len(matches) != 1:
            raise LabelError("mock requires exactly one actual source SVG text node for non-target " + item["id"])
        element = matches[0]
        if id(element) in used:
            raise LabelError("multiple non-target IDs resolve to the same source SVG text node")
        used.add(id(element))
        selected.append((item, element))
    output = []
    for index, (item, element) in enumerate(selected):
        if injected == "non_target_missing" and index == 0:
            continue
        element = copy.deepcopy(element)
        element.attrib["data-non-target-id"] = item["id"]
        element.attrib.pop("data-label-id", None)
        element.attrib.pop("data-language", None)
        if injected in {"non_target_omit", "non_target_char"} and index == 0:
            text = item["text"]
            if injected == "non_target_omit":
                text = text[:-1]
            else:
                text = ("x" if text[0] != "x" else "y") + text[1:]
            for child in list(element):
                element.remove(child)
            element.text = text
        output.append(ET.tostring(element, encoding="unicode"))
    return output


def mock_render(args):
    manifest = load_json(args.manifest)
    layout = load_json(args.layout)
    source = Path(manifest["source_image"])
    if sha256(source) != manifest["source_sha256"]:
        raise LabelError("source hash changed after prepare")
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    width, height = manifest.get("source_size") or [1000, 700]
    mime = "image/svg+xml" if source.suffix.lower() == ".svg" else ("image/png" if source.suffix.lower() == ".png" else "image/jpeg")
    encoded = base64.b64encode(source.read_bytes()).decode("ascii")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%s" height="%s" viewBox="0 0 %s %s">' % (width, height, width, height),
           '<image data-role="protected-source" data-source-sha256="%s" width="100%%" height="100%%" href="data:%s;base64,%s"/>' %
           (manifest["source_sha256"], mime, encoded)]
    injected = args.inject
    svg.extend(_mock_non_target_elements(source, manifest, injected))
    if injected == "non_target_extra":
        svg.append('<text x="5" y="20">INJECTED-EXTRA-NON-TARGET</text>')
    skipped = False
    for index, item in enumerate(layout["items"]):
        if injected == "missing" and index == 0:
            skipped = True
            continue
        text = item["target_text"]
        lang = item["language"]
        if injected == "char" and index == 0:
            text = ("x" if text[0] != "x" else "y") + text[1:]
        if injected == "qualifier" and index == 0:
            qualifiers = manifest["labels"][0]["required_substrings"][lang]
            if not qualifiers:
                raise LabelError("qualifier injection requires a qualifier on the first label")
            text = text.replace(qualifiers[0], "", 1)
        segments = _wrap_segments(text, item["font_size_used"],
                                  item["available_box"]["height"] if abs(item["rotation"] % 180) == 90 else item["available_box"]["width"])
        box = item["available_box"]
        svg.append('<rect data-label-background="%s" x="%s" y="%s" width="%s" height="%s" fill="%s"/>' %
                   (escape(item["label_id"]), box["x"], box["y"], box["width"], box["height"], escape(item["background"])))
        line_height = item["font_size_used"] * 1.25
        x, y = box["x"] + 3, box["y"] + item["font_size_used"]
        transform = ""
        if item["rotation"]:
            transform = ' transform="rotate(%s %s %s)"' % (item["rotation"], box["x"], box["y"])
        tspans = []
        for line_index, segment in enumerate(segments):
            tspans.append('<tspan xml:space="preserve" data-break-before="%s" x="%s" y="%s">%s</tspan>' %
                          (segment["break_before"], x, y + line_index * line_height, escape(segment["text"])))
        svg.append('<text data-label-id="%s" data-language="%s" font-family="%s" font-size="%s" fill="#111111"%s>%s</text>' %
                   (escape(item["label_id"]), lang, escape(item["font"]["family"]), item["font_size_used"], transform, "".join(tspans)))
    if injected == "language":
        first = layout["items"][0]
        extra = "zh" if first["language"] == "en" else "en"
        svg.append('<text data-label-id="%s" data-language="%s" x="5" y="20">INJECTED-EXTRA-LANGUAGE</text>' %
                   (escape(first["label_id"]), extra))
    svg.append("</svg>")
    image = out / "corrected.svg"
    image.write_text("\n".join(svg) + "\n", encoding="utf-8")
    records = extract_svg_labels(image)
    non_target_svg = extract_svg_non_target(image, manifest)
    digest = sha256(image)
    write_json(out / "rendered_labels.json", {"image_sha256": digest, "method": "svg-dom", "records": records,
                                              "non_target_records": non_target_svg["records"],
                                              "unexpected_text_records": non_target_svg["unexpected_records"]})
    write_json(out / "generation_runs.json", {"runs": [], "synthetic": True})
    write_json(out / "visual_review.json", {
        "synthetic": True, "reviewer": "deterministic-local-mock", "status": "passed",
        "image_sha256": digest, "label_ids": [x["label_id"] for x in manifest["labels"]],
        "protected_element_ids": manifest["protected_element_ids"], "non_target_preserved": True,
        "overflow_free": True, "overlap_free": True, "injected_error": injected,
        "notes": "Synthetic SVG mock only; no Harness image tool or agent visual review was used.",
    })
    (out / "modification_notes.md").write_text(
        "# Synthetic local mock\n\nNo image-generation model was called. This output is only an implementation fixture and must remain partial. Injected error: `%s`.\n" % injected,
        encoding="utf-8")
    write_json(out / "label_manifest.json", manifest)
    write_json(out / "layout_plan.json", layout)
    print(json.dumps({"ok": True, "synthetic": True, "partial_required": True,
                      "image": str(image), "injected_error": injected,
                      "missing_injected": skipped}, ensure_ascii=False, indent=2))
    return 0


def _contains_cjk(text):
    return any("\u3400" <= char <= "\u9fff" for char in text)


def compare_labels(manifest, records):
    expected = {(x["label_id"], x["language"]): x["target_text"] for x in manifest["render_items"]}
    actual = {}
    errors, audits = [], []
    for record in records:
        if not isinstance(record, dict):
            errors.append("rendered label record must be an object")
            continue
        key = (str(record.get("label_id", "")), str(record.get("language", "")))
        if key in actual:
            errors.append("duplicate rendered label/language: %s/%s" % key)
        actual[key] = record.get("actual_text")
    for key in sorted(set(expected) - set(actual)):
        errors.append("missing rendered label/language: %s/%s" % key)
    for key in sorted(set(actual) - set(expected)):
        errors.append("unexpected rendered label/language: %s/%s" % key)
    required = {(label["label_id"], lang): values
                for label in manifest["labels"] for lang, values in label["required_substrings"].items()}
    for key in sorted(set(expected) & set(actual)):
        wanted, observed = expected[key], actual[key]
        item_errors = []
        if not isinstance(observed, str) or observed != wanted:
            item_errors.append("character mismatch")
        if key[1] == "en" and isinstance(observed, str) and _contains_cjk(observed):
            item_errors.append("CJK text is bound to English")
        for qualifier in required.get(key, []):
            if not isinstance(observed, str) or qualifier not in observed:
                item_errors.append("required qualifier missing: " + qualifier)
        errors.extend("%s/%s: %s" % (key[0], key[1], message) for message in item_errors)
        audits.append({"label_id": key[0], "language": key[1], "expected_text": wanted,
                       "actual_text": observed, "pass": not item_errors, "errors": item_errors})
    for key in sorted(set(expected) - set(actual)):
        audits.append({"label_id": key[0], "language": key[1], "expected_text": expected[key],
                       "actual_text": None, "pass": False, "errors": ["missing rendered label"]})
    return errors, audits


def compare_non_target_text(manifest, extracted):
    """Compare every actual non-target SVG character and reject all extra text."""
    expected = {item["id"]: item["text"] for item in manifest.get("non_target_text", [])}
    records = extracted.get("records", [])
    unexpected = extracted.get("unexpected_records", [])
    actual, errors, audits = {}, [], []
    for record in records:
        text_id = str(record.get("id", ""))
        if text_id in actual:
            errors.append("duplicate non-target text ID: " + text_id)
        actual[text_id] = record.get("actual_text")
    for text_id in sorted(set(expected) - set(actual)):
        errors.append("missing non-target text ID: " + text_id)
        audits.append({"id": text_id, "expected_text": expected[text_id], "actual_text": None,
                       "pass": False, "errors": ["missing non-target text"]})
    for text_id in sorted(set(actual) - set(expected)):
        errors.append("unexpected non-target text ID: " + text_id)
    for text_id in sorted(set(expected) & set(actual)):
        wanted, observed = expected[text_id], actual[text_id]
        item_errors = []
        if not isinstance(observed, str) or observed != wanted:
            item_errors.append("non-target character mismatch")
        audits.append({"id": text_id, "expected_text": wanted, "actual_text": observed,
                       "pass": not item_errors, "errors": item_errors})
        errors.extend("%s: %s" % (text_id, message) for message in item_errors)
    for record in unexpected:
        observed = record.get("actual_text")
        errors.append("unexpected extra SVG text: " + (observed if isinstance(observed, str) else repr(observed)))
    return errors, audits


def _validate_layout(manifest, layout):
    try:
        expected = build_layout(manifest)
    except Exception as exc:
        return ["layout is invalid: " + str(exc)]
    if layout != expected:
        return ["layout_plan differs from measured manifest layout"]
    return []


def _validate_review(manifest, review, digest):
    errors = []
    if review.get("image_sha256") != digest:
        errors.append("visual review is not bound to the actual image SHA-256")
    if review.get("status") != "passed":
        errors.append("visual review did not pass")
    if set(review.get("label_ids", [])) != {x["label_id"] for x in manifest["labels"]}:
        errors.append("visual review label IDs do not match the manifest")
    if set(review.get("protected_element_ids", [])) != set(manifest["protected_element_ids"]):
        errors.append("visual review protected element IDs do not match the manifest")
    for key, message in (("non_target_preserved", "non-target graphics/text were not preserved"),
                         ("overflow_free", "visual overflow remains"),
                         ("overlap_free", "visual overlap remains")):
        if review.get(key) is not True:
            errors.append(message)
    return errors


def _validate_provenance(manifest, runs_path, digest, synthetic):
    if not runs_path.is_file():
        return ["generation_runs.json is missing"], []
    payload = load_json(runs_path)
    runs = payload.get("runs")
    if not isinstance(runs, list):
        return ["generation_runs.json runs must be a list"], []
    if synthetic:
        return [], []
    errors = []
    matching = [run for run in runs if isinstance(run, dict) and run.get("synthetic") is False and
                run.get("tool_type") in {"deterministic-vector", "deterministic-raster"} and
                run.get("output_sha256") == digest and run.get("source_sha256") == manifest["source_sha256"] and
                run.get("tool") and run.get("whole_image_replacement") is False]
    generative_final = [run for run in runs if isinstance(run, dict) and run.get("synthetic") is False and
                        run.get("tool_type") == "harness-image" and run.get("output_sha256") == digest]
    if generative_final:
        errors.append("generative whole-image output cannot be the final artifact")
    if not matching:
        errors.append("no deterministic final local-render run binds source/final hashes and forbids whole-image replacement")
    return errors, matching


def _actual_outputs(out, image, contract):
    candidates = ["label_manifest.json", "layout_plan.json", "rendered_labels.json", "label_audit.json",
                  "canvas_audit.json", "visual_review.json", "generation_runs.json", "modification_notes.md", "qa.json", "result.json"]
    if image.is_file() and out.resolve() in image.resolve().parents:
        candidates.insert(0, image.resolve().relative_to(out.resolve()).as_posix())
    candidates.extend(required_artifacts(contract))
    result = []
    for name in candidates:
        try:
            path = output_path(out, name)
        except ContractError:
            continue
        if path.is_file() and path.stat().st_size > 0 and name not in result:
            result.append(name)
    return result


def validate(args):
    case = load_json(args.case)
    manifest = load_json(args.manifest)
    layout = load_json(args.layout)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    errors, limitations = [], list(args.limitation)
    try:
        authoritative = normalize_case(case, Path(args.input_dir or Path(args.case).parent))
        if authoritative != manifest:
            errors.append("label manifest differs from authoritative case binding")
    except Exception as exc:
        errors.append("authoritative case could not be normalized: " + str(exc))
    errors.extend(_validate_layout(manifest, layout))
    image = Path(args.image) if args.image else output_path(out, manifest["output_file"])
    svg_records = None
    non_target_svg = {"records": [], "unexpected_records": []}
    if not image.is_file() or image.stat().st_size == 0:
        errors.append("modified image is missing or empty")
        digest = None
    else:
        if out.resolve() not in image.resolve().parents:
            errors.append("modified image must be inside output directory")
        digest = sha256(image)
        if image.suffix.lower() == ".svg":
            try:
                svg_records = extract_svg_labels(image)
                non_target_svg = extract_svg_non_target(image, manifest)
            except Exception as exc:
                errors.append("SVG cannot be parsed: " + str(exc))
                svg_records = []
                non_target_svg = {"records": [], "unexpected_records": []}

    if digest:
        try:
            canvas_report = audit_canvas(manifest, image)
        except Exception as exc:
            canvas_report = {"method": "audit-exception", "pass": False, "canvas_locked": False,
                             "errors": ["canvas audit could not complete: " + str(exc)]}
        errors.extend(canvas_report.get("errors", []))
        if not canvas_report.get("errors") and canvas_report.get("pass") is not True:
            errors.append("canvas/non-target audit did not pass")
    else:
        canvas_report = {"method": "unavailable", "pass": None, "canvas_locked": False,
                         "errors": ["canvas/non-target audit unavailable without an actual image"]}
    write_json(out / "canvas_audit.json", canvas_report)

    review_path = Path(args.visual_review) if args.visual_review else out / "visual_review.json"
    review = {}
    if not review_path.is_file():
        errors.append("visual_review.json is missing")
    else:
        review = load_json(review_path)
        if digest:
            errors.extend(_validate_review(manifest, review, digest))
    synthetic = review.get("synthetic") is True
    if synthetic:
        limitations.append("Synthetic local implementation fixture only; no official case, visual success, or score is claimed.")

    sidecar_path = Path(args.rendered_labels) if args.rendered_labels else out / "rendered_labels.json"
    sidecar = None
    records = []
    if not sidecar_path.is_file():
        errors.append("rendered_labels.json is missing")
    else:
        sidecar = load_json(sidecar_path)
        if digest and sidecar.get("image_sha256") != digest:
            errors.append("rendered label report is not bound to the actual image SHA-256")
        if not isinstance(sidecar.get("records"), list):
            errors.append("rendered_labels.json records must be a list")
        else:
            records = sidecar["records"]
    if digest and svg_records is not None:
        if sidecar and records != svg_records:
            errors.append("rendered label sidecar differs from actual SVG text nodes")
        if sidecar:
            for sidecar_key, actual_key in (("non_target_records", "records"),
                                            ("unexpected_text_records", "unexpected_records")):
                if sidecar_key in sidecar and sidecar[sidecar_key] != non_target_svg[actual_key]:
                    errors.append("non-target sidecar differs from actual SVG text nodes: " + sidecar_key)
        records = svg_records
    elif digest and sidecar and sidecar.get("method") != "agent-visual-transcription":
        # A synthetic fixture may validate its exact render-command binding. An
        # official raster result still requires inspection and visual transcription;
        # renderer-supplied expected text must never masquerade as observed OCR.
        if not (synthetic and sidecar.get("method") == "deterministic-raster-command"):
            errors.append("official raster labels require agent-visual-transcription after opening the actual image")
    if not digest:
        records = []  # Never accept a stale sidecar when no actual image can be hashed.

    non_target_errors, non_target_audits = [], []
    if digest and svg_records is not None:
        non_target_errors, non_target_audits = compare_non_target_text(manifest, non_target_svg)
        errors.extend(non_target_errors)

    gate_enabled = not args.disable_label_gate
    non_target_audit = {
        "method": "actual-svg-dom" if digest and svg_records is not None else ("outside-target-pixel-diff" if digest else "unavailable"),
        "pass": (not non_target_errors) if digest and svg_records is not None else None,
        "records": non_target_audits, "unexpected_records": non_target_svg["unexpected_records"] if digest and svg_records is not None else [],
        "errors": non_target_errors,
    }
    if gate_enabled:
        label_errors, audits = compare_labels(manifest, records)
        errors.extend(label_errors)
        audit = {"gate_enabled": True,
                 "method": "actual-svg-dom" if digest and svg_records is not None else ((sidecar or {}).get("method") if digest else "unavailable"),
                 "image_sha256": digest, "pass": not label_errors and not non_target_errors, "records": audits,
                 "errors": label_errors + non_target_errors, "non_target_text": non_target_audit}
    else:
        audit = {"gate_enabled": False, "pass": None, "records": [], "errors": non_target_errors,
                 "non_target_text": non_target_audit,
                 "note": "v0 control: per-label character/language/missing-label comparisons deliberately disabled."}
    write_json(out / "label_audit.json", audit)

    runs_path = Path(args.generation_runs) if args.generation_runs else out / "generation_runs.json"
    provenance_errors, matching_runs = _validate_provenance(manifest, runs_path, digest, synthetic)
    errors.extend(provenance_errors)
    if not (out / "modification_notes.md").is_file():
        errors.append("modification_notes.md is missing")
    contract = output_contract(case)
    for artifact in required_artifacts(contract):
        if artifact in {"result.json", "qa.json"}:
            continue
        path = output_path(out, artifact)
        if not path.is_file() or path.stat().st_size == 0:
            errors.append("required artifact missing or empty: " + artifact)

    limitations.extend(str(x) for x in review.get("limitations", []))
    limitations = list(dict.fromkeys(limitations))
    overrides = parse_overrides(args.field)
    for key in overrides:
        if key in AUTHORITATIVE_FIELDS or any(key.startswith(x + ".") or x.startswith(key + ".") for x in AUTHORITATIVE_FIELDS):
            raise ContractError("authoritative result field cannot be overridden: " + key)
    result = {
        "case_id": case_id(case), "status": "failed" if errors else "success",
        "image_file": (image.resolve().relative_to(out.resolve()).as_posix()
                       if image.is_file() and out.resolve() in image.resolve().parents
                       else (str(image.resolve()) if image.is_file() else manifest["output_file"])),
        "outputs": [], "label_audit": "label_audit.json", "canvas_audit": "canvas_audit.json",
        "visual_review": "visual_review.json", "generation_runs": "generation_runs.json", "qa_report": "qa.json",
        "synthetic": synthetic, "gate_enabled": gate_enabled,
        "canvas_locked": canvas_report.get("pass") is True,
        "limitations": limitations, "errors": errors,
    }
    missing = []
    for field in required_fields(contract):
        _, present = get_dotted(result, field)
        if present:
            continue
        if field in overrides:
            set_dotted(result, field, overrides[field])
        else:
            set_dotted(result, field, None)
            missing.append(field)
    if missing:
        result["limitations"].append("Unrecognized mandatory fields need truthful --field values: " + ", ".join(missing))
    if not errors and (synthetic or result["limitations"]):
        result["status"] = "partial"
    qa = {"ok": not errors, "synthetic": synthetic, "official_score": False, "gate_enabled": gate_enabled,
          "checks": {"authoritative_binding": not any("authoritative" in x or "manifest differs" in x for x in errors),
                     "layout": not any("layout" in x for x in errors),
                     "label_contract": (not label_errors) if gate_enabled else None,
                     "non_target_text": non_target_audit["pass"],
                     "canvas_lock": canvas_report.get("pass") is True,
                     "non_target_objects_or_pixels": canvas_report.get("pass") is True,
                     "visual_review": bool(digest) and not any(x.startswith("visual review") or x in {
                         "non-target graphics/text were not preserved", "visual overflow remains", "visual overlap remains"
                     } for x in errors),
                     "real_tool_provenance": True if synthetic else bool(matching_runs) and not provenance_errors,
                     "contract_artifacts": not any("required artifact" in x for x in errors),
                     "result_fields": not missing},
          "errors": errors, "limitations": result["limitations"],
          "real_tool_runs": [{"tool": x.get("tool"), "request_id": x.get("request_id")} for x in matching_runs]}
    write_json(out / "qa.json", qa)
    result["outputs"] = _actual_outputs(out, image, contract)
    write_json(out / "result.json", result)
    result["outputs"] = _actual_outputs(out, image, contract)
    write_json(out / "result.json", result)
    print(json.dumps({"ok": qa["ok"], "status": result["status"], "synthetic": synthetic,
                      "gate_enabled": gate_enabled, "errors": errors,
                      "missing_fields": missing, "result": str(out / "result.json")}, ensure_ascii=False, indent=2))
    return 0 if qa["ok"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--case", required=True)
    p.add_argument("--input-dir", required=True)
    p.add_argument("--work-dir", required=True)
    p.set_defaults(func=prepare)
    injections = ("none", "char", "qualifier", "language", "missing", "non_target_missing",
                  "non_target_omit", "non_target_char", "non_target_extra", "non_target_graphic",
                  "canvas_size", "whole_redraw")
    for command in ("local-render", "mock-render"):
        p = sub.add_parser(command)
        p.add_argument("--manifest", required=True)
        p.add_argument("--layout", required=True)
        p.add_argument("--output-dir", required=True)
        p.add_argument("--inject", choices=injections, default="none")
        if command == "local-render":
            p.add_argument("--execution-mode", choices=("synthetic", "official"), default="synthetic")
        p.set_defaults(func=local_render)
    p = sub.add_parser("validate")
    p.add_argument("--case", required=True)
    p.add_argument("--manifest", required=True)
    p.add_argument("--layout", required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--input-dir")
    p.add_argument("--image")
    p.add_argument("--rendered-labels")
    p.add_argument("--visual-review")
    p.add_argument("--generation-runs")
    p.add_argument("--disable-label-gate", action="store_true")
    p.add_argument("--field", action="append", default=[])
    p.add_argument("--limitation", action="append", default=[])
    p.set_defaults(func=validate)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc), "type": type(exc).__name__}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
