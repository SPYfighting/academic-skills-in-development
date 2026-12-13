#!/usr/bin/env python3
"""Apply a real slide→layout→master and placeholder idx/type map to every slide."""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
import zipfile
from collections import Counter
from pathlib import Path

from contract import load_json, sha256, write_json

TITLE_TYPES = {"TITLE", "CENTER_TITLE"}
BODY_TYPES = {"BODY", "OBJECT", "TEXT"}
R_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P_NS = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
THEME_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme"
TEXT_PROPERTY_TAGS = {A_NS + "rPr", A_NS + "defRPr", A_NS + "endParaRPr"}
DIRECT_TYPEFACE_TAGS = {A_NS + name for name in ("latin", "ea", "cs")}
NONSOLID_FILL_TAGS = {A_NS + name for name in ("noFill", "gradFill", "pattFill", "blipFill", "grpFill")}
SEMANTIC_ATTRIBUTES = ("b", "i", "u", "strike", "baseline", "cap")


def ph_type(shape):
    if not getattr(shape, "is_placeholder", False):
        return None
    try:
        return shape.placeholder_format.type.name
    except Exception:
        return str(shape.placeholder_format.type)


def ph_idx(shape):
    return int(shape.placeholder_format.idx) if getattr(shape, "is_placeholder", False) else None


def image_hash(shape):
    try:
        return hashlib.sha256(shape.image.blob).hexdigest()
    except Exception:
        return None


def shape_paragraphs(shape):
    if getattr(shape, "has_text_frame", False):
        return [p.text for p in shape.text_frame.paragraphs]
    if getattr(shape, "has_table", False):
        return [p.text for row in shape.table.rows for cell in row.cells for p in cell.text_frame.paragraphs]
    if hasattr(shape, "shapes"):
        return [text for child in shape.shapes for text in shape_paragraphs(child)]
    return []


def image_hashes(shape):
    digest = image_hash(shape)
    hashes = [digest] if digest else []
    if hasattr(shape, "shapes"):
        hashes.extend(child_hash for child in shape.shapes for child_hash in image_hashes(child))
    return hashes


def notes_text(slide):
    try:
        return slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
    except Exception:
        return ""


def all_layouts(prs):
    return [layout for master in prs.slide_masters for layout in master.slide_layouts]


def remove_all_slides(prs):
    for slide_id in list(prs.slides._sldIdLst):
        prs.part.drop_rel(slide_id.rId)
        prs.slides._sldIdLst.remove(slide_id)


def remove_shape(shape):
    shape._element.getparent().remove(shape._element)


def source_paragraph_records(shapes):
    """Retain source paragraph XML and its owning part for safe text transfer."""
    records = []
    for shape in shapes:
        if getattr(shape, "has_text_frame", False):
            records.extend((shape, p) for p in shape.text_frame.paragraphs)
        elif getattr(shape, "has_table", False):
            records.extend((shape, p) for row in shape.table.rows for cell in row.cells
                           for p in cell.text_frame.paragraphs)
    return records


def add_local_exception(record, kind, detail):
    for item in record["exceptions"]:
        if item["kind"] == kind and item["detail"] == detail:
            item["count"] += 1
            return
    record["exceptions"].append({"kind": kind, "detail": detail, "count": 1})


def copy_text_paragraph(source_shape, target_shape, source_paragraph):
    """Copy paragraph/run semantics; rebind only unambiguous external text links."""
    element = copy.deepcopy(source_paragraph._p)
    exceptions = []
    for node in list(element.iter()):
        for attribute, old_rid in list(node.attrib.items()):
            if not attribute.startswith(R_NS):
                continue
            try:
                rel = source_shape.part.rels[old_rid]
            except Exception:
                rel = None
            if rel is not None and rel.is_external:
                node.set(attribute, target_shape.part.get_or_add_ext_rel(rel.reltype, rel.target_ref))
                continue
            if node.tag in {A_NS + "hlinkClick", A_NS + "hlinkMouseOver"}:
                node.getparent().remove(node)
                exceptions.append({"kind": "internal_or_unresolved_text_link_retained_as_text",
                                   "detail": "Link relationship was not guessed; visible text and run semantics remain.", "count": 1})
            else:
                del node.attrib[attribute]
                exceptions.append({"kind": "unresolved_text_relationship_removed",
                                   "detail": "Only the relationship attribute was removed; visible text remains.", "count": 1})
    return element, exceptions


def fill_text(target, sources):
    if not getattr(target, "has_text_frame", False):
        raise ValueError("target placeholder has no text frame")
    records = source_paragraph_records(sources)
    frame = target.text_frame
    frame.clear()
    frame.word_wrap = True
    copy_exceptions = []
    if records:
        body = frame._txBody
        first = body.p_lst[0]
        for index, (source_shape, source_paragraph) in enumerate(records):
            paragraph, exceptions = copy_text_paragraph(source_shape, target, source_paragraph)
            copy_exceptions.extend(exceptions)
            if index == 0:
                body.replace(first, paragraph)
            else:
                body.append(paragraph)
    return target, copy_exceptions


def semantic_properties(properties):
    if properties is None:
        return {name: None for name in SEMANTIC_ATTRIBUTES}
    return {name: properties.get(name) for name in SEMANTIC_ATTRIBUTES}


def paragraph_semantics(paragraph):
    ppr = paragraph._p.pPr
    default = ppr.find(A_NS + "defRPr") if ppr is not None else None
    return {"text": paragraph.text, "level": int(paragraph.level),
            "paragraph_defaults": semantic_properties(default),
            "runs": [{"text": run.text, "semantic": semantic_properties(run._r.rPr)} for run in paragraph.runs]}


def semantic_signature_sources(sources):
    paragraphs = [paragraph for _shape, paragraph in source_paragraph_records(sources)]
    payload = [paragraph_semantics(paragraph) for paragraph in paragraphs]
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {"paragraph_count": len(payload), "run_count": sum(len(item["runs"]) for item in payload),
            "semantic_sha256": hashlib.sha256(encoded).hexdigest()}


def semantic_signature_shape(shape):
    paragraphs = list(shape.text_frame.paragraphs) if getattr(shape, "has_text_frame", False) else []
    payload = [paragraph_semantics(paragraph) for paragraph in paragraphs]
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {"paragraph_count": len(payload), "run_count": sum(len(item["runs"]) for item in payload),
            "semantic_sha256": hashlib.sha256(encoded).hexdigest()}


def text_inheritance_context(layout, placeholder):
    if placeholder:
        return {"confirmed": True, "mode": "target_placeholder_layout_master",
                "detail": "Slide placeholder inherits through the verified target layout and master."}
    master = layout.slide_master
    other_style = master.element.find(".//" + P_NS + "otherStyle")
    try:
        theme = master.part.part_related_by(THEME_REL)
    except Exception:
        theme = None
    confirmed = other_style is not None and theme is not None
    return {"confirmed": confirmed, "mode": "target_master_other_style",
            "detail": "Plain text boxes use the target master otherStyle and its theme." if confirmed else
                      "Target master otherStyle/theme is unavailable; source direct font/color is retained as an explicit local exception."}


def normalize_text_formatting(shape, layout, *, placeholder, sources, page, copy_exceptions=()):
    """Remove direct font family/size/color while retaining local scientific semantics."""
    context = text_inheritance_context(layout, placeholder)
    record = {"page": page, "actual_shape_id": int(shape.shape_id), "placeholder": placeholder,
              "inheritance": context, "removed": {"typeface": 0, "size": 0, "solid_fill": 0},
              "exceptions": [], "expected_semantics": semantic_signature_sources(sources),
              "policy": "Clear direct latin/ea/cs, sz and solidFill; preserve bold/italic/underline/strike/baseline/cap and disclosed exceptions."}
    for exception in copy_exceptions:
        add_local_exception(record, exception["kind"], exception["detail"])
    if not context["confirmed"]:
        record["status"] = "source_format_retained"
        add_local_exception(record, "target_text_inheritance_unconfirmed", context["detail"])
        return record
    for properties in [node for node in shape._element.iter() if node.tag in TEXT_PROPERTY_TAGS]:
        if "sz" in properties.attrib:
            del properties.attrib["sz"]
            record["removed"]["size"] += 1
        for child in list(properties):
            if child.tag in DIRECT_TYPEFACE_TAGS:
                properties.remove(child)
                record["removed"]["typeface"] += 1
            elif child.tag == A_NS + "solidFill":
                properties.remove(child)
                record["removed"]["solid_fill"] += 1
            elif child.tag == A_NS + "sym":
                add_local_exception(record, "symbol_typeface_preserved",
                                    "Symbol typeface can carry scientific meaning and was not normalized away.")
            elif child.tag in NONSOLID_FILL_TAGS:
                add_local_exception(record, "nonsolid_text_fill_preserved",
                                    "Non-solid/no-fill text formatting was not guessed to be a simple source color.")
    record["status"] = "normalized_with_local_exceptions" if record["exceptions"] else "normalized"
    return record


def verify_theme_normalization(shape, expected):
    if shape is None or not getattr(shape, "has_text_frame", False):
        return {"page": expected["page"], "actual_shape_id": expected["actual_shape_id"], "ok": False,
                "error": "normalized text shape missing after reopen"}
    actual_semantics = semantic_signature_shape(shape)
    semantics_ok = actual_semantics == expected["expected_semantics"]
    violations = []
    if expected["inheritance"]["confirmed"]:
        allowed_size = expected.get("allowed_font_size_pt")
        for properties in [node for node in shape._element.iter() if node.tag in TEXT_PROPERTY_TAGS]:
            size = properties.get("sz")
            if size is not None and (allowed_size is None or size != str(int(round(allowed_size * 100)))):
                violations.append("unexpected_direct_size:" + size)
            for child in properties:
                if child.tag in DIRECT_TYPEFACE_TAGS:
                    violations.append("residual_direct_typeface:" + child.tag.rsplit("}", 1)[-1])
                elif child.tag == A_NS + "solidFill":
                    violations.append("residual_direct_solid_fill")
                elif child.tag == A_NS + "sym" and not any(item["kind"] == "symbol_typeface_preserved" for item in expected["exceptions"]):
                    violations.append("undisclosed_symbol_typeface")
                elif child.tag in NONSOLID_FILL_TAGS and not any(item["kind"] == "nonsolid_text_fill_preserved" for item in expected["exceptions"]):
                    violations.append("undisclosed_nonsolid_text_fill")
    elif not any(item["kind"] == "target_text_inheritance_unconfirmed" for item in expected["exceptions"]):
        violations.append("unconfirmed inheritance lacks an explicit local exception")
    return {"page": expected["page"], "actual_shape_id": expected["actual_shape_id"],
            "ok": semantics_ok and not violations, "semantic_format_preserved": semantics_ok,
            "actual_semantics": actual_semantics, "direct_format_violations": violations,
            "inheritance_mode": expected["inheritance"]["mode"],
            "verification_scope": "Direct font family/size/color XML and local semantic run properties after save/reopen; not renderer-specific font substitution."}


def weighted_length(text):
    return sum(1.0 if ord(char) > 255 else 0.56 for char in text)


def text_fits(shape, font_size):
    if not getattr(shape, "has_text_frame", False):
        return True
    width = max(12.0, (int(shape.width) - int(shape.text_frame.margin_left) - int(shape.text_frame.margin_right)) / 12700.0)
    height = max(12.0, (int(shape.height) - int(shape.text_frame.margin_top) - int(shape.text_frame.margin_bottom)) / 12700.0)
    used = 0.0
    for paragraph in shape.text_frame.paragraphs:
        chunks = paragraph.text.split("\n") or [""]
        lines = sum(max(1, math.ceil(weighted_length(chunk) * font_size / width)) for chunk in chunks)
        used += lines * font_size * 1.24 + font_size * 0.12
    return used <= height


def fit_text(shape, role):
    from pptx.enum.text import MSO_AUTO_SIZE
    from pptx.util import Pt
    if not getattr(shape, "has_text_frame", False) or not shape.text_frame.text:
        return {"fit": True, "size_applied": None}
    shape.text_frame.word_wrap = True
    shape.text_frame.auto_size = MSO_AUTO_SIZE.NONE
    start, minimum, step = (30, 18, 2) if role in {"title", "subtitle"} else (20, 14, 1)
    if text_fits(shape, start):
        return {"fit": True, "size_applied": None, "estimated_at_pt": start}
    for size in range(start, minimum - 1, -step):
        if text_fits(shape, size):
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(size)
            return {"fit": True, "size_applied": size}
    for paragraph in shape.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(minimum)
    return {"fit": text_fits(shape, minimum), "size_applied": minimum, "overflow_at_minimum": not text_fits(shape, minimum)}


ASPECT_RATIO_TOLERANCE = 0.01


def contain(shape, left, top, width, height):
    """Contain native image pixels; never derive aspect ratio from a stretched shape."""
    try:
        shape.crop_left = shape.crop_right = shape.crop_top = shape.crop_bottom = 0
    except Exception:
        pass
    try:
        pixel_width, pixel_height = shape.image.size
    except Exception as exc:
        raise ValueError("native image pixel dimensions are required for aspect-safe placement") from exc
    if pixel_width <= 0 or pixel_height <= 0:
        raise ValueError("native image pixel dimensions must be positive")
    scale = min(int(width) / pixel_width, int(height) / pixel_height)
    new_width, new_height = int(pixel_width * scale), int(pixel_height * scale)
    shape.left = int(left + (width - new_width) / 2)
    shape.top = int(top + (height - new_height) / 2)
    shape.width, shape.height = new_width, new_height


def picture_aspect_check(shape, page, tolerance=ASPECT_RATIO_TOLERANCE):
    """Compare native pixel ratio with final EMU display ratio after save/reopen."""
    if shape is None:
        return {"page": page, "ok": False, "error": "mapped picture shape missing after reopen"}
    pixel_width, pixel_height = shape.image.size
    native = pixel_width / pixel_height
    displayed = float(shape.width) / float(shape.height)
    relative_error = abs(displayed - native) / native
    crops = [float(shape.crop_left), float(shape.crop_right), float(shape.crop_top), float(shape.crop_bottom)]
    return {"page": page, "shape_id": int(shape.shape_id), "native_pixel_width": pixel_width,
            "native_pixel_height": pixel_height, "native_aspect_ratio": native,
            "display_aspect_ratio": displayed, "relative_error": relative_error,
            "tolerance": tolerance, "crop_values": crops,
            "ok": relative_error <= tolerance and all(abs(value) < 1e-9 for value in crops)}


def clone_related_shape(source_slide, target_slide, source_shape, scale_x, scale_y):
    element = copy.deepcopy(source_shape._element)
    for node in element.iter():
        for attribute, old_rid in list(node.attrib.items()):
            if not attribute.startswith(R_NS):
                continue
            rel = source_slide.part.rels[old_rid]
            if rel.is_external:
                new_rid = target_slide.part.get_or_add_ext_rel(rel.reltype, rel.target_ref)
            else:
                new_rid = target_slide.part.relate_to(rel.target_part, rel.reltype)
            node.set(attribute, new_rid)
    if getattr(source_shape, "is_placeholder", False):
        for node in element.iter():
            if node.tag.endswith("}ph"):
                node.getparent().remove(node)
                break
    target_slide.shapes._spTree.insert_element_before(element, "p:extLst")
    cloned = target_slide.shapes[-1]
    cloned.left, cloned.top = int(source_shape.left * scale_x), int(source_shape.top * scale_y)
    cloned.width, cloned.height = int(source_shape.width * scale_x), int(source_shape.height * scale_y)
    return cloned


def output_manifest_slide(slide, page):
    paragraphs, images = [], []
    for shape in slide.shapes:
        paragraphs.extend(shape_paragraphs(shape))
        images.extend(image_hashes(shape))
    text = "\n".join(paragraphs)
    return {"page": page, "paragraphs": paragraphs, "notes": notes_text(slide), "image_sha256": sorted(images),
            "numeric_tokens": re.findall(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:%|\s?[A-Za-zμ°]+)?", text)}


def compare_content(expected, actual):
    source_paragraphs = Counter(text for text in expected["paragraphs"] if text != "")
    target_paragraphs = Counter(text for text in actual["paragraphs"] if text != "")
    missing_paragraphs = list((source_paragraphs - target_paragraphs).elements())
    missing_images = list((Counter(expected["image_sha256"]) - Counter(actual["image_sha256"])).elements())
    numeric_equal = Counter(expected["numeric_tokens"]) == Counter(actual["numeric_tokens"])
    notes_equal = expected["notes"] == actual["notes"]
    return {"page": expected["page"], "ok": not missing_paragraphs and not missing_images and numeric_equal and notes_equal,
            "missing_paragraphs": missing_paragraphs, "missing_image_sha256": missing_images,
            "numeric_tokens_equal": numeric_equal, "notes_equal": notes_equal}


def _adapt_impl(source_path, template_path, map_path, output_dir, work_dir):
    from pptx import Presentation
    from pptx.util import Inches
    source_path, template_path = Path(source_path).resolve(), Path(template_path).resolve()
    output_dir, work_dir = Path(output_dir).resolve(), Path(work_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    mapping = load_json(map_path)
    if mapping.get("source_sha256") != sha256(source_path) or mapping.get("template_sha256") != sha256(template_path):
        raise ValueError("map is stale: source/template SHA-256 differs")
    shutil.copy2(source_path, work_dir / "last_valid_source.pptx")
    source, target = Presentation(str(source_path)), Presentation(str(template_path))
    layouts = all_layouts(target)
    remove_all_slides(target)
    scale_x = target.slide_width / source.slide_width
    scale_y = target.slide_height / source.slide_height
    page_records, changes, warnings = [], [], []
    used_layout_partnames = {layout.part.partname for layout in layouts}
    for index, (source_slide, page_map) in enumerate(zip(source.slides, mapping["pages"]), 1):
        if page_map["page_number"] != index:
            raise ValueError("map pages must be ordered and cover every source slide")
        layout = layouts[page_map["target_layout_index"]]
        slide = target.slides.add_slide(layout)
        source_by_id = {int(shape.shape_id): shape for shape in source_slide.shapes}
        used_placeholder_ids, actual_slots = set(), []
        theme_expectations = []
        picture_fallbacks = [slot for slot in page_map["slots"] if slot["content_role"] == "picture" and slot["mode"] == "editable_fallback"]
        page_change = {"page": index, "source_slide_id": int(source_slide.slide_id), "layout": layout.name,
                       "local_overrides": [], "fallbacks": []}
        for slot_map in page_map["slots"]:
            ids = slot_map["source_shape_ids"]
            sources = [source_by_id[sid] for sid in ids]
            role, target_placeholder = slot_map["content_role"], None
            if slot_map["target_idx"] is not None:
                target_placeholder = next((shape for shape in slide.placeholders if ph_idx(shape) == slot_map["target_idx"]), None)
            if slot_map.get("mode") == "placeholder" and target_placeholder is None:
                raise ValueError(f"page {index}: mapped placeholder idx {slot_map['target_idx']} was not cloned")
            if target_placeholder is not None and ph_type(target_placeholder) != slot_map["target_type"]:
                raise ValueError(f"page {index}: cloned placeholder idx/type differs from map")
            local = {"page": index, "content_role": role, "source_shape_ids": ids,
                     "requested_target_idx": slot_map["target_idx"], "requested_target_type": slot_map["target_type"]}
            if target_placeholder is not None:
                used_placeholder_ids.add(target_placeholder.shape_id)
                if role == "picture":
                    for number, source_shape in enumerate(sources):
                        current = target_placeholder if number == 0 else None
                        box = (target_placeholder.left, target_placeholder.top, target_placeholder.width, target_placeholder.height)
                        picture = current.insert_picture(io.BytesIO(source_shape.image.blob)) if current else slide.shapes.add_picture(io.BytesIO(source_shape.image.blob), box[0], box[1])
                        contain(picture, *box)
                        local.update({"mode": "placeholder", "actual_shape_id": int(picture.shape_id),
                                      "actual_placeholder_idx": ph_idx(picture), "actual_placeholder_type": ph_type(picture),
                                      "inherited_properties": ["layout_geometry", "theme_fonts", "theme_colors"],
                                      "local_overrides": ["picture contained without crop"]})
                else:
                    _filled, copy_exceptions = fill_text(target_placeholder, sources)
                    theme = normalize_text_formatting(target_placeholder, layout, placeholder=True, sources=sources,
                                                      page=index, copy_exceptions=copy_exceptions)
                    theme_expectations.append(theme)
                    fit = fit_text(target_placeholder, role)
                    theme["allowed_font_size_pt"] = fit.get("size_applied")
                    if fit.get("size_applied"):
                        page_change["local_overrides"].append({"content_role": role, "font_size_pt": fit["size_applied"], "reason": "estimated text overflow; content unchanged"})
                    if not fit["fit"]:
                        warnings.append({"page": index, "type": "text_overflow", "content_role": role, "detail": "minimum readable size reached; manual layout review required"})
                    local.update({"mode": "placeholder", "actual_shape_id": int(target_placeholder.shape_id),
                                  "actual_placeholder_idx": ph_idx(target_placeholder), "actual_placeholder_type": ph_type(target_placeholder),
                                  "inherited_properties": ["layout_geometry", "theme_fonts", "theme_colors"],
                                  "theme_normalization": theme, "text_fit": fit})
                    page_change["local_overrides"].append({"content_role": role, "actual_shape_id": int(target_placeholder.shape_id),
                                                           "reason": "source direct font family/size/color cleared for target layout/master inheritance",
                                                           "theme_status": theme["status"], "local_exception_count": len(theme["exceptions"])})
            else:
                if role == "title":
                    box = (Inches(0.55), Inches(0.3), target.slide_width - Inches(1.1), Inches(1.0))
                elif role == "subtitle":
                    box = (Inches(0.6), Inches(1.25), target.slide_width - Inches(1.2), Inches(0.8))
                elif role == "body":
                    width = target.slide_width * (0.48 if picture_fallbacks else 1.0) - Inches(0.8)
                    box = (Inches(0.55), Inches(1.45), width, target.slide_height - Inches(2.0))
                else:
                    box = (target.slide_width * 0.55, Inches(1.5), target.slide_width * 0.38, target.slide_height - Inches(2.1))
                if role == "picture":
                    for number, source_shape in enumerate(sources):
                        cell_height = int(box[3] / max(1, len(sources)))
                        picture = slide.shapes.add_picture(io.BytesIO(source_shape.image.blob), box[0], box[1] + number * cell_height)
                        contain(picture, box[0], box[1] + number * cell_height, box[2], cell_height)
                        local.update({"mode": "editable_fallback", "actual_shape_id": int(picture.shape_id),
                                      "actual_placeholder_idx": None, "actual_placeholder_type": None,
                                      "fallback_reason": slot_map["fallback_reason"], "local_overrides": ["editable picture; contained without crop"]})
                else:
                    text_shape = slide.shapes.add_textbox(*[int(value) for value in box])
                    _filled, copy_exceptions = fill_text(text_shape, sources)
                    theme = normalize_text_formatting(text_shape, layout, placeholder=False, sources=sources,
                                                      page=index, copy_exceptions=copy_exceptions)
                    theme_expectations.append(theme)
                    fit = fit_text(text_shape, role)
                    theme["allowed_font_size_pt"] = fit.get("size_applied")
                    local.update({"mode": "editable_fallback", "actual_shape_id": int(text_shape.shape_id),
                                  "actual_placeholder_idx": None, "actual_placeholder_type": None,
                                  "fallback_reason": slot_map["fallback_reason"], "local_overrides": ["editable text box geometry"],
                                  "theme_normalization": theme, "text_fit": fit})
                    page_change["local_overrides"].append({"content_role": role, "actual_shape_id": int(text_shape.shape_id),
                                                           "reason": "plain fallback text box normalized only when target master otherStyle/theme inheritance is confirmed",
                                                           "theme_status": theme["status"], "local_exception_count": len(theme["exceptions"])})
                    if not fit["fit"]:
                        warnings.append({"page": index, "type": "text_overflow", "content_role": role, "detail": "fallback at minimum readable size still overflows"})
                page_change["fallbacks"].append({"content_role": role, "reason": slot_map["fallback_reason"], "actual_shape_id": local["actual_shape_id"]})
                warnings.append({"page": index, "type": "placeholder_fallback", "content_role": role, "detail": slot_map["fallback_reason"]})
            actual_slots.append(local)
        if picture_fallbacks:
            picture_left = target.slide_width * 0.52
            for shape in slide.shapes:
                if (getattr(shape, "has_text_frame", False) and shape.text_frame.text and shape.top >= Inches(1.3)
                        and shape.left < picture_left and shape.left + shape.width > picture_left):
                    shape.width = int(picture_left - shape.left - Inches(0.15))
                    fit = fit_text(shape, "body")
                    if not fit["fit"]:
                        warnings.append({"page": index, "type": "text_overflow", "content_role": "body",
                                         "detail": "text overflows after reserving picture-fallback area"})
                    page_change["local_overrides"].append({"shape_id": int(shape.shape_id), "reason": "reserve non-overlapping area for picture fallback",
                                                           "text_fit": fit})
        for shape in list(slide.placeholders):
            if shape.shape_id not in used_placeholder_ids and not shape.text:
                remove_shape(shape)
        for shape_id in page_map["auxiliary_source_shape_ids"]:
            try:
                cloned = clone_related_shape(source_slide, slide, source_by_id[shape_id], scale_x, scale_y)
                page_change["local_overrides"].append({"source_shape_id": shape_id, "actual_shape_id": int(cloned.shape_id),
                                                       "reason": "auxiliary/unsupported semantic slot copied as editable local shape"})
                if getattr(cloned, "has_text_frame", False):
                    theme = normalize_text_formatting(cloned, layout, placeholder=False, sources=[source_by_id[shape_id]], page=index)
                    theme_expectations.append(theme)
                    page_change["local_overrides"].append({"source_shape_id": shape_id, "actual_shape_id": int(cloned.shape_id),
                                                           "reason": "auxiliary plain text box font/color normalization",
                                                           "theme_status": theme["status"], "local_exception_count": len(theme["exceptions"])})
            except Exception as exc:
                warnings.append({"page": index, "type": "object_copy_failed", "source_shape_id": shape_id, "detail": f"{type(exc).__name__}: {exc}"})
                page_change["fallbacks"].append({"source_shape_id": shape_id, "reason": "object copy failed; see warning"})
        if source_slide.has_notes_slide:
            slide.notes_slide.notes_text_frame.text = notes_text(source_slide)
        page_records.append({"page": index, "source_slide_id": int(source_slide.slide_id), "slide_partname": None,
                             "target_layout_index": page_map["target_layout_index"], "target_layout": layout.name,
                             "target_layout_partname": str(layout.part.partname), "target_master_partname": str(layout.slide_master.part.partname),
                             "placeholder_map": actual_slots, "theme_normalization": theme_expectations})
        changes.append(page_change)
    if len(target.slides) != len(source.slides) or len(page_records) != len(source.slides):
        raise ValueError("full-deck coverage failure")
    temporary = output_dir / "presentation.tmp.pptx"
    final = output_dir / "presentation.pptx"
    target.save(str(temporary))
    with zipfile.ZipFile(temporary) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("PPTX package contains duplicate part names")
        if archive.testzip() is not None:
            raise ValueError("PPTX ZIP CRC failure")
    reopened = Presentation(str(temporary))
    expected_by_page = {slide["page"]: slide for slide in load_json(work_dir / "source_manifest.json")["slides"]}
    content_checks, chain_checks, bounds_checks, aspect_ratio_checks = [], [], [], []
    theme_checks = []
    for page, (slide, record) in enumerate(zip(reopened.slides, page_records), 1):
        layout, master = slide.slide_layout, slide.slide_layout.slide_master
        record["slide_partname"] = str(slide.part.partname)
        chain_ok = (str(layout.part.partname) == record["target_layout_partname"] and
                    str(master.part.partname) == record["target_master_partname"] and layout.part.partname in used_layout_partnames)
        chain_checks.append({"page": page, "ok": chain_ok, "slide": record["slide_partname"],
                             "layout": str(layout.part.partname), "master": str(master.part.partname)})
        for slot in record["placeholder_map"]:
            if slot.get("content_role") == "picture":
                picture = next((item for item in slide.shapes if item.shape_id == slot["actual_shape_id"]), None)
                aspect = picture_aspect_check(picture, page)
                slot["aspect_ratio"] = aspect
                aspect_ratio_checks.append(aspect)
            if slot["mode"] != "placeholder":
                continue
            shape = next((item for item in slide.shapes if item.shape_id == slot["actual_shape_id"]), None)
            slot["verified"] = bool(shape is not None and ph_idx(shape) == slot["actual_placeholder_idx"] and ph_type(shape) == slot["actual_placeholder_type"])
        for expected_theme in record.get("theme_normalization", []):
            theme_shape = next((item for item in slide.shapes if item.shape_id == expected_theme["actual_shape_id"]), None)
            theme_check = verify_theme_normalization(theme_shape, expected_theme)
            theme_checks.append(theme_check)
            expected_theme["verified"] = theme_check["ok"]
            expected_theme["verification"] = theme_check
        content_checks.append(compare_content(expected_by_page[page], output_manifest_slide(slide, page)))
        out_of_bounds = []
        for shape in slide.shapes:
            if shape.left < -1000 or shape.top < -1000 or shape.left + shape.width > reopened.slide_width + 1000 or shape.top + shape.height > reopened.slide_height + 1000:
                out_of_bounds.append(int(shape.shape_id))
        bounds_checks.append({"page": page, "ok": not out_of_bounds, "out_of_bounds_shape_ids": out_of_bounds})
    os.replace(temporary, final)
    object_errors = [w for w in warnings if w["type"] == "object_copy_failed"]
    fallbacks = [w for w in warnings if w["type"] == "placeholder_fallback"]
    overflows = [w for w in warnings if w["type"] == "text_overflow"]
    placeholder_ok = all(slot.get("verified", True) for page in page_records for slot in page["placeholder_map"])
    aspect_ratio_ok = all(item["ok"] for item in aspect_ratio_checks)
    theme_ok = all(item["ok"] for item in theme_checks)
    theme_exceptions = [{"page": item["page"], "actual_shape_id": item["actual_shape_id"], **exception}
                        for page in page_records for item in page.get("theme_normalization", [])
                        for exception in item["exceptions"]]
    core_ok = (all(item["ok"] for item in chain_checks + content_checks + bounds_checks) and
               placeholder_ok and aspect_ratio_ok and theme_ok and not object_errors)
    template_ok = all(item["ok"] for item in chain_checks) and not fallbacks
    report = {"schema_version": "slide-adaptation-report/v1", "ok": core_ok,
              "status": "passed" if core_ok and not warnings else "partial" if core_ok else "failed",
              "case_id": mapping["case_id"], "presentation": "presentation.pptx", "presentation_sha256": sha256(final),
              "slide_count": len(reopened.slides), "expected_slide_count": len(source.slides),
              "source_sha256": sha256(source_path), "template_sha256": sha256(template_path),
              "chain_checks": chain_checks, "content_checks": content_checks, "bounds_checks": bounds_checks,
              "aspect_ratio_checks": aspect_ratio_checks, "aspect_ratio_ok": aspect_ratio_ok,
              "aspect_ratio_tolerance": ASPECT_RATIO_TOLERANCE,
              "inheritance_chain_ok": all(item["ok"] for item in chain_checks),
              "placeholder_map_ok": placeholder_ok,
              "theme_normalization_ok": theme_ok, "theme_normalization_checks": theme_checks,
              "theme_consistency": "normalized_with_local_exceptions" if theme_exceptions and theme_ok else
                                   "normalized" if theme_ok else "failed",
              "theme_local_exceptions": theme_exceptions,
              "scientific_content_unchanged": all(item["ok"] for item in content_checks),
              "shape_bounds_ok": all(item["ok"] for item in bounds_checks),
              "template_compliance": "passed" if template_ok else "partial", "fallback_count": len(fallbacks),
              "overflow_count": len(overflows), "warnings": warnings,
              "limitations": ["Geometry/text-fit checks are estimates and do not replace rendered visual review.",
                              "Theme normalization removes direct font family/size/solid color only from safely identified text placeholders/plain text boxes; disclosed symbol, non-solid-fill, link, or unconfirmed-inheritance exceptions remain.",
                              "Complex OLE, SmartArt, animation, and chart parts are copied only when OPC relationships can be preserved; copy failures are explicit."],
              "fit_rule": "Wrap first; title 30→18 pt, body 20→14 pt only when estimated overflow; contain native image pixels without crop or stretch; relative aspect-ratio tolerance 1%."}
    mapping["pages"] = page_records
    write_json(output_dir / "adaptation_map.json", mapping)
    write_json(output_dir / "adaptation_report.json", report)
    write_json(output_dir / "source_manifest.json", load_json(work_dir / "source_manifest.json"))
    write_json(output_dir / "template_inventory.json", load_json(work_dir / "template_inventory.json"))
    write_json(output_dir / "changes.json", {"schema_version": "slide-adaptation-changes/v1", "version": "v1.2.0",
                                             "tag": "slide-template-layout-adapter-v1.2.0", "source_preserved_at": str(work_dir / "last_valid_source.pptx"),
                                             "pages": changes})
    print(json.dumps({"ok": report["ok"], "status": report["status"], "slides": report["slide_count"],
                      "fallbacks": len(fallbacks), "overflows": len(overflows),
                      "theme_normalization_ok": theme_ok, "theme_local_exceptions": len(theme_exceptions),
                      "scientific_content_unchanged": report["scientific_content_unchanged"]}, ensure_ascii=False, indent=2))
    return 0 if core_ok else 2


def _clean_adaptation_outputs(output_dir, protected=()):
    protected = {Path(path).resolve() for path in protected}
    for name in ("presentation.pptx", "presentation.tmp.pptx", "presentation.candidate.tmp.pptx"):
        path = Path(output_dir) / name
        if path.resolve() not in protected:
            path.unlink(missing_ok=True)


def adapt(source_path, template_path, map_path, output_dir, work_dir):
    """Remove stale/failed candidates without touching source or parent decks."""
    source_path, template_path = Path(source_path).resolve(), Path(template_path).resolve()
    output_dir = Path(output_dir).resolve()
    protected = (source_path, template_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    if (output_dir / "presentation.pptx").resolve() in set(protected):
        raise ValueError("output presentation.pptx must not replace the source or template")
    _clean_adaptation_outputs(output_dir, protected)
    try:
        rc = _adapt_impl(source_path, template_path, map_path, output_dir, work_dir)
    except Exception:
        _clean_adaptation_outputs(output_dir, protected)
        raise
    if rc != 0:
        _clean_adaptation_outputs(output_dir, protected)
    return rc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--template", required=True)
    parser.add_argument("--map", required=True)
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args(argv)
    try:
        return adapt(args.source, args.template, args.map, args.output_dir, args.work_dir)
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        write_json(Path(args.output_dir) / "adaptation_report.json", {"ok": False, "status": "failed", "errors": [error],
                                                                       "limitations": [error], "slide_count": 0})
        print(json.dumps({"ok": False, "status": "failed", "error": error}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
