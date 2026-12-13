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
    records = []
    for shape in shapes:
        if getattr(shape, "has_text_frame", False):
            records.extend((p.text, int(p.level)) for p in shape.text_frame.paragraphs)
        elif getattr(shape, "has_table", False):
            records.extend((p.text, int(p.level)) for row in shape.table.rows for cell in row.cells
                           for p in cell.text_frame.paragraphs)
    return records


def fill_text(target, sources):
    if not getattr(target, "has_text_frame", False):
        raise ValueError("target placeholder has no text frame")
    records = source_paragraph_records(sources)
    frame = target.text_frame
    frame.clear()
    frame.word_wrap = True
    for index, (text, level) in enumerate(records):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.text = text
        paragraph.level = min(level, 8)
    return target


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


def chart_fingerprint(shape):
    """Hash editable chart XML and every direct chart relationship target."""
    if not getattr(shape, "has_chart", False):
        raise ValueError("shape has no editable chart part")
    part = shape.chart.part
    relationships = []
    for rid, rel in part.rels.items():
        item = {"rId": rid, "reltype": rel.reltype, "is_external": bool(rel.is_external)}
        if rel.is_external:
            item["target_ref"] = rel.target_ref
        else:
            target_part = rel.target_part
            item["target_content_type"] = target_part.content_type
            item["target_sha256"] = hashlib.sha256(target_part.blob).hexdigest()
        relationships.append(item)
    return {"partname": str(part.partname), "xml_sha256": hashlib.sha256(part.blob).hexdigest(),
            "relationships": sorted(relationships, key=lambda item: item["rId"])}


def chart_expectation(source_shape, cloned, page):
    fingerprint = chart_fingerprint(source_shape)
    return {"page": page, "source_shape_id": int(source_shape.shape_id),
            "actual_shape_id": int(cloned.shape_id), "kind": "chart", "status": "pending",
            "source_partname": fingerprint["partname"], "source_xml_sha256": fingerprint["xml_sha256"],
            "source_relationships": fingerprint["relationships"]}


def verify_chart(expectation, slide):
    """A same-looking picture is not accepted: reopen editable chart XML and rels."""
    shape = next((item for item in slide.shapes if int(item.shape_id) == expectation["actual_shape_id"]), None)
    if shape is None:
        expectation.update({"status": "partial", "preserved": False, "error": "cloned chart shape missing after reopen"})
        return expectation
    try:
        actual = chart_fingerprint(shape)
        xml_ok = actual["xml_sha256"] == expectation["source_xml_sha256"]
        relationships_ok = actual["relationships"] == expectation["source_relationships"]
        expectation.update({"status": "preserved" if xml_ok and relationships_ok else "partial",
                            "preserved": xml_ok and relationships_ok, "editable_chart": True,
                            "actual_partname": actual["partname"], "actual_xml_sha256": actual["xml_sha256"],
                            "actual_relationships": actual["relationships"],
                            "xml_equal": xml_ok, "relationships_equal": relationships_ok})
        if not expectation["preserved"]:
            expectation["error"] = "chart XML or direct relationship fingerprints differ; preservation is unverified"
    except Exception as exc:
        expectation.update({"status": "partial", "preserved": False, "editable_chart": False,
                            "error": f"{type(exc).__name__}: {exc}"})
    return expectation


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
    page_records, changes, warnings, complex_expectations = [], [], [], []
    used_layout_partnames = {layout.part.partname for layout in layouts}
    for index, (source_slide, page_map) in enumerate(zip(source.slides, mapping["pages"]), 1):
        if page_map["page_number"] != index:
            raise ValueError("map pages must be ordered and cover every source slide")
        layout = layouts[page_map["target_layout_index"]]
        slide = target.slides.add_slide(layout)
        source_by_id = {int(shape.shape_id): shape for shape in source_slide.shapes}
        complex_kinds = {int(item["source_shape_id"]): item["kind"] for item in page_map.get("complex_objects", [])}
        used_placeholder_ids, actual_slots = set(), []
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
                    fill_text(target_placeholder, sources)
                    fit = fit_text(target_placeholder, role)
                    if fit.get("size_applied"):
                        page_change["local_overrides"].append({"content_role": role, "font_size_pt": fit["size_applied"], "reason": "estimated text overflow; content unchanged"})
                    if not fit["fit"]:
                        warnings.append({"page": index, "type": "text_overflow", "content_role": role, "detail": "minimum readable size reached; manual layout review required"})
                    local.update({"mode": "placeholder", "actual_shape_id": int(target_placeholder.shape_id),
                                  "actual_placeholder_idx": ph_idx(target_placeholder), "actual_placeholder_type": ph_type(target_placeholder),
                                  "inherited_properties": ["layout_geometry", "theme_fonts", "theme_colors"],
                                  "text_fit": fit})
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
                    fill_text(text_shape, sources)
                    fit = fit_text(text_shape, role)
                    local.update({"mode": "editable_fallback", "actual_shape_id": int(text_shape.shape_id),
                                  "actual_placeholder_idx": None, "actual_placeholder_type": None,
                                  "fallback_reason": slot_map["fallback_reason"], "local_overrides": ["editable text box geometry"], "text_fit": fit})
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
            kind = complex_kinds.get(shape_id)
            try:
                source_shape = source_by_id[shape_id]
                cloned = clone_related_shape(source_slide, slide, source_shape, scale_x, scale_y)
                if kind == "chart":
                    complex_expectations.append(chart_expectation(source_shape, cloned, index))
                    reason = "non-placeholder chart copied as editable XML with source relationships; save/reopen verification required"
                else:
                    if kind:
                        complex_expectations.append({"page": index, "source_shape_id": shape_id,
                                                     "actual_shape_id": int(cloned.shape_id), "kind": kind,
                                                     "status": "partial", "preserved": False, "editable_xml_copied": True,
                                                     "error": f"{kind} XML was copied best-effort, but v2 lossless verification is scoped to charts"})
                    reason = "auxiliary/unsupported semantic slot copied as editable local shape; non-chart preservation is best-effort"
                page_change["local_overrides"].append({"source_shape_id": shape_id, "actual_shape_id": int(cloned.shape_id),
                                                       "reason": reason})
            except Exception as exc:
                if kind:
                    complex_expectations.append({"page": index, "source_shape_id": shape_id, "actual_shape_id": None,
                                                 "kind": kind, "status": "partial", "preserved": False,
                                                 "error": f"{kind} copy failed: {type(exc).__name__}: {exc}"})
                warnings.append({"page": index, "type": "object_copy_failed", "source_shape_id": shape_id,
                                 "complex_kind": kind or "other", "status": "partial",
                                 "detail": f"{type(exc).__name__}: {exc}"})
                page_change["fallbacks"].append({"source_shape_id": shape_id, "status": "partial",
                                                 "reason": "object could not be copied safely; no text/image substitute fabricated"})
        if source_slide.has_notes_slide:
            slide.notes_slide.notes_text_frame.text = notes_text(source_slide)
        page_records.append({"page": index, "source_slide_id": int(source_slide.slide_id), "slide_partname": None,
                             "target_layout_index": page_map["target_layout_index"], "target_layout": layout.name,
                             "target_layout_partname": str(layout.part.partname), "target_master_partname": str(layout.slide_master.part.partname),
                             "placeholder_map": actual_slots,
                             "complex_objects": [item for item in complex_expectations if item["page"] == index]})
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
    complex_object_checks = [verify_chart(item, reopened.slides[item["page"] - 1])
                             if item.get("kind") == "chart" and item.get("actual_shape_id") is not None else item
                             for item in complex_expectations]
    for item in complex_object_checks:
        if not item.get("preserved"):
            warning = {"page": item["page"], "type": "complex_object_partial", "source_shape_id": item["source_shape_id"],
                       "complex_kind": item.get("kind", "unknown"),
                       "detail": item.get("error", "complex-object preservation was not verified")}
            if warning not in warnings:
                warnings.append(warning)
    expected_by_page = {slide["page"]: slide for slide in load_json(work_dir / "source_manifest.json")["slides"]}
    content_checks, chain_checks, bounds_checks, aspect_ratio_checks = [], [], [], []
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
    complex_objects_ok = all(item.get("preserved") for item in complex_object_checks)
    core_ok = (all(item["ok"] for item in chain_checks + content_checks + bounds_checks) and
               placeholder_ok and aspect_ratio_ok)
    template_ok = all(item["ok"] for item in chain_checks) and not fallbacks
    report = {"schema_version": "slide-adaptation-report/v2", "ok": core_ok,
              "status": "passed" if core_ok and not warnings else "partial" if core_ok else "failed",
              "case_id": mapping["case_id"], "presentation": "presentation.pptx", "presentation_sha256": sha256(final),
              "slide_count": len(reopened.slides), "expected_slide_count": len(source.slides),
              "source_sha256": sha256(source_path), "template_sha256": sha256(template_path),
              "chain_checks": chain_checks, "content_checks": content_checks, "bounds_checks": bounds_checks,
              "aspect_ratio_checks": aspect_ratio_checks, "aspect_ratio_ok": aspect_ratio_ok,
              "aspect_ratio_tolerance": ASPECT_RATIO_TOLERANCE,
              "inheritance_chain_ok": all(item["ok"] for item in chain_checks),
              "placeholder_map_ok": placeholder_ok,
              "complex_object_checks": complex_object_checks, "complex_objects_ok": complex_objects_ok,
              "complex_objects_preserved": complex_objects_ok,
              "complex_object_count": len(complex_object_checks), "object_copy_failure_count": len(object_errors),
              "scientific_content_unchanged": all(item["ok"] for item in content_checks),
              "shape_bounds_ok": all(item["ok"] for item in bounds_checks),
              "template_compliance": "passed" if template_ok else "partial", "fallback_count": len(fallbacks),
              "overflow_count": len(overflows), "warnings": warnings,
              "limitations": ["Geometry/text-fit checks are estimates and do not replace rendered visual review.",
                              "Verified preservation is scoped to encountered non-placeholder charts: chart XML and direct chart relationship target bytes must match after save/reopen. OLE, SmartArt, media, animation, and unencountered chart variants remain best-effort and are not claimed lossless; failures or mismatches are explicit partial delivery."],
              "fit_rule": "Wrap first; title 30→18 pt, body 20→14 pt only when estimated overflow; contain native image pixels without crop or stretch; relative aspect-ratio tolerance 1%."}
    mapping["pages"] = page_records
    write_json(output_dir / "adaptation_map.json", mapping)
    write_json(output_dir / "adaptation_report.json", report)
    write_json(output_dir / "source_manifest.json", load_json(work_dir / "source_manifest.json"))
    write_json(output_dir / "template_inventory.json", load_json(work_dir / "template_inventory.json"))
    write_json(output_dir / "changes.json", {"schema_version": "slide-adaptation-changes/v2", "version": "v1.1.0",
                                             "tag": "slide-template-layout-adapter-v1.1.0", "source_preserved_at": str(work_dir / "last_valid_source.pptx"),
                                             "pages": changes})
    print(json.dumps({"ok": report["ok"], "status": report["status"], "slides": report["slide_count"],
                      "fallbacks": len(fallbacks), "overflows": len(overflows),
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
