#!/usr/bin/env python3
"""Source-geometry-first adaptation onto real target layout/master/theme chains."""
from __future__ import annotations

import copy
import json
import os
import shutil
import zipfile
from itertools import zip_longest
from pathlib import Path

from contract import load_json, sha256, write_json

P_NS = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
TITLE_TYPES = {"TITLE", "CENTER_TITLE"}
BODY_TYPES = {"BODY", "OBJECT", "TEXT"}


def compatible_types(source_type, target_type):
    if source_type == target_type:
        return True
    return (source_type in TITLE_TYPES and target_type in TITLE_TYPES or
            source_type in BODY_TYPES and target_type in BODY_TYPES)


def placeholder_element(shape):
    return shape._element.find(".//" + P_NS + "ph")


def choose_target_placeholder(source_shape, layout, used, ph_type, ph_idx):
    if not getattr(source_shape, "is_placeholder", False):
        return None
    source_type, source_idx = ph_type(source_shape), ph_idx(source_shape)
    candidates = [shape for shape in layout.placeholders
                  if (ph_idx(shape), ph_type(shape)) not in used and
                  compatible_types(source_type, ph_type(shape))]
    same_idx = [shape for shape in candidates if ph_idx(shape) == source_idx]
    ordered = same_idx or sorted(candidates, key=lambda shape: (ph_idx(shape) is None, ph_idx(shape) or 0))
    return ordered[0] if ordered else None


def set_placeholder(cloned, target_placeholder, ph_idx):
    source_ph = placeholder_element(cloned)
    target_ph = placeholder_element(target_placeholder)
    if source_ph is None or target_ph is None:
        raise ValueError("confirmed placeholder mapping lost its p:ph element")
    source_ph.set("idx", str(ph_idx(target_placeholder)))
    if target_ph.get("type") is None:
        source_ph.attrib.pop("type", None)
    else:
        source_ph.set("type", target_ph.get("type"))


def remove_placeholder_marker(cloned):
    marker = placeholder_element(cloned)
    if marker is not None:
        marker.getparent().remove(marker)


def clone_source_shape(source_slide, target_slide, source_shape):
    """Copy one shape and relationships without scaling, fitting, or reformatting."""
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
    target_slide.shapes._spTree.insert_element_before(element, "p:extLst")
    cloned = target_slide.shapes[-1]
    # Placeholders without local xfrm inherit from their old layout. Materialize the
    # resolved source EMU values before attaching the target layout; no scaling occurs.
    cloned.left, cloned.top = int(source_shape.left), int(source_shape.top)
    cloned.width, cloned.height = int(source_shape.width), int(source_shape.height)
    return cloned


def shape_records(shapes, prefix=""):
    records = []
    for index, shape in enumerate(shapes):
        path = f"{prefix}{index}"
        rotation = getattr(shape, "rotation", None)
        records.append({"path": path, "shape_id": int(shape.shape_id), "name": shape.name,
                        "xml_tag": shape._element.tag,
                        "left": int(shape.left), "top": int(shape.top),
                        "width": int(shape.width), "height": int(shape.height),
                        "rotation": None if rotation is None else float(rotation)})
        if hasattr(shape, "shapes"):
            records.extend(shape_records(shape.shapes, path + "."))
    return records


def geometry_check(source_slide, output_slide, page):
    expected, actual = shape_records(source_slide.shapes), shape_records(output_slide.shapes)
    mismatches = []
    for left, right in zip_longest(expected, actual):
        if left != right:
            mismatches.append({"source": left, "output": right})
    return {"page": page, "ok": not mismatches, "source_object_count": len(expected),
            "output_object_count": len(actual), "coordinate_unit": "EMU", "tolerance_emu": 0,
            "recursive_groups": True, "mismatches": mismatches}


def z_order_check(source_slide, output_slide, page):
    expected = [int(shape.shape_id) for shape in source_slide.shapes]
    actual = [int(shape.shape_id) for shape in output_slide.shapes]
    return {"page": page, "ok": expected == actual, "source_shape_ids": expected, "output_shape_ids": actual}


def iter_pictures(shapes, image_hash):
    for shape in shapes:
        if image_hash(shape):
            yield shape
        if hasattr(shape, "shapes"):
            yield from iter_pictures(shape.shapes, image_hash)


def clear_slide_background(slide):
    background = slide._element.cSld.find(P_NS + "bg")
    if background is not None:
        slide._element.cSld.remove(background)


def adapt_geometry_first(source_path, template_path, map_path, output_dir, work_dir):
    # Reuse the champion's manifest/content/aspect functions unchanged. The only
    # behavioral replacement is how source objects are attached to target pages.
    from adapt_deck import (all_layouts, compare_content, image_hash, notes_text,
                            output_manifest_slide, ph_idx, ph_type, picture_aspect_check,
                            remove_all_slides, remove_shape)
    from pptx import Presentation

    source_path, template_path = Path(source_path).resolve(), Path(template_path).resolve()
    output_dir, work_dir = Path(output_dir).resolve(), Path(work_dir).resolve()
    mapping = load_json(map_path)
    if mapping.get("source_sha256") != sha256(source_path) or mapping.get("template_sha256") != sha256(template_path):
        raise ValueError("map is stale: source/template SHA-256 differs")
    shutil.copy2(source_path, work_dir / "last_valid_source.pptx")
    source, target = Presentation(str(source_path)), Presentation(str(template_path))
    if len(mapping.get("pages", [])) != len(source.slides):
        raise ValueError("map pages must cover every source slide")
    layouts = all_layouts(target)
    # Keep the source coordinate canvas so identical object EMUs cannot be clipped
    # merely because the template uses a different page size.
    target.slide_width, target.slide_height = source.slide_width, source.slide_height
    remove_all_slides(target)
    page_records, changes, warnings, exceptions = [], [], [], []
    used_layout_partnames = {layout.part.partname for layout in layouts}

    for index, (source_slide, page_map) in enumerate(zip(source.slides, mapping["pages"]), 1):
        if page_map["page_number"] != index:
            raise ValueError("map pages must be ordered and cover every source slide")
        layout = layouts[page_map["target_layout_index"]]
        if (str(layout.part.partname) != page_map["target_layout_partname"] or
                str(layout.slide_master.part.partname) != page_map["target_master_partname"]):
            raise ValueError(f"page {index}: mapped layout/master identity differs from inventory")
        slide = target.slides.add_slide(layout)
        # New slides clone target placeholders. Remove only those empty automatic
        # clones; layout/master objects remain untouched and source z-order starts clean.
        for automatic_shape in list(slide.shapes):
            remove_shape(automatic_shape)
        clear_slide_background(slide)
        used_target, object_map, page_exceptions = set(), [], []
        page_change = {"page": index, "source_slide_id": int(source_slide.slide_id),
                       "layout": layout.name, "background": "target_layout_master",
                       "source_canvas_emu": [int(source.slide_width), int(source.slide_height)],
                       "geometry_changes": [], "font_color_changes": [], "local_overrides": [],
                       "exceptions": page_exceptions}

        for z_index, source_shape in enumerate(source_slide.shapes):
            source_placeholder = bool(getattr(source_shape, "is_placeholder", False))
            source_type = ph_type(source_shape) if source_placeholder else None
            target_placeholder = choose_target_placeholder(source_shape, layout, used_target, ph_type, ph_idx)
            cloned = clone_source_shape(source_slide, slide, source_shape)
            item = {"z_index": z_index, "source_shape_id": int(source_shape.shape_id),
                    "actual_shape_id": int(cloned.shape_id), "name": source_shape.name,
                    "source_placeholder": source_placeholder, "source_placeholder_type": source_type,
                    "source_placeholder_idx": ph_idx(source_shape) if source_placeholder else None,
                    "source_geometry": {"left": int(source_shape.left), "top": int(source_shape.top),
                                        "width": int(source_shape.width), "height": int(source_shape.height)},
                    "direct_formatting": "retained", "mode": "source_shape_copy",
                    "actual_placeholder_idx": None, "actual_placeholder_type": None,
                    "inherited_properties": ["target_layout_master_theme"], "verified": True}
            if source_placeholder and target_placeholder is not None:
                set_placeholder(cloned, target_placeholder, ph_idx)
                used_target.add((ph_idx(target_placeholder), ph_type(target_placeholder)))
                item.update({"mode": "placeholder", "actual_placeholder_idx": ph_idx(target_placeholder),
                             "actual_placeholder_type": ph_type(target_placeholder),
                             "inherited_properties": ["target_layout_master_theme", "target_placeholder_text_styles"],
                             "local_overrides": ["source_geometry_xfrm"]})
                page_change["local_overrides"].append({"shape_id": int(cloned.shape_id),
                                                       "reason": "source placeholder geometry retained while target text/theme inheritance is enabled"})
            elif source_placeholder:
                remove_placeholder_marker(cloned)
                exception = {"page": index, "shape_id": int(cloned.shape_id),
                             "kind": "placeholder_mapping_unconfirmed",
                             "source_placeholder_type": source_type,
                             "source_placeholder_idx": ph_idx(source_shape),
                             "resolution": "source geometry/content retained as editable local shape; no fake placeholder claimed"}
                page_exceptions.append(exception)
                exceptions.append(exception)
                warnings.append({"page": index, "type": "mapping_exception", **exception})
                item.update({"mode": "source_geometry_local", "fallback_reason": exception["kind"],
                             "local_overrides": ["source_geometry_xfrm", "placeholder_marker_removed_for_unconfirmed_mapping"]})
            object_map.append(item)

        if source_slide.has_notes_slide:
            slide.notes_slide.notes_text_frame.text = notes_text(source_slide)
        page_records.append({"page": index, "source_slide_id": int(source_slide.slide_id),
                             "slide_partname": None, "target_layout_index": page_map["target_layout_index"],
                             "target_layout": layout.name, "target_layout_partname": str(layout.part.partname),
                             "target_master_partname": str(layout.slide_master.part.partname),
                             "target_theme_partname": str(layout.slide_master.part.part_related_by(
                                 "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme").partname),
                             "background_inheritance": "target_layout_master", "object_map": object_map,
                             "placeholder_map": [item for item in object_map if item["source_placeholder"]],
                             "exceptions": page_exceptions})
        changes.append(page_change)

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
    geometry_checks, z_order_checks = [], []
    for page, (source_slide, slide, record) in enumerate(zip(source.slides, reopened.slides, page_records), 1):
        layout, master = slide.slide_layout, slide.slide_layout.slide_master
        record["slide_partname"] = str(slide.part.partname)
        theme_part = master.part.part_related_by("http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme")
        chain_ok = (str(layout.part.partname) == record["target_layout_partname"] and
                    str(master.part.partname) == record["target_master_partname"] and
                    str(theme_part.partname) == record["target_theme_partname"] and
                    layout.part.partname in used_layout_partnames)
        chain_checks.append({"page": page, "ok": chain_ok, "slide": record["slide_partname"],
                             "layout": str(layout.part.partname), "master": str(master.part.partname),
                             "theme": str(theme_part.partname), "background": "target_layout_master"})
        geometry_checks.append(geometry_check(source_slide, slide, page))
        z_order_checks.append(z_order_check(source_slide, slide, page))
        for item in record["object_map"]:
            shape = next((candidate for candidate in slide.shapes if candidate.shape_id == item["actual_shape_id"]), None)
            if not item["source_placeholder"]:
                item["verified"] = shape is not None
                continue
            if item["mode"] == "placeholder":
                target_match = next((candidate for candidate in layout.placeholders
                                     if ph_idx(candidate) == item["actual_placeholder_idx"] and
                                     compatible_types(item["source_placeholder_type"], ph_type(candidate))), None)
                item["verified"] = bool(shape is not None and getattr(shape, "is_placeholder", False) and
                                        ph_idx(shape) == item["actual_placeholder_idx"] and
                                        ph_type(shape) == item["actual_placeholder_type"] and target_match is not None)
            else:
                item["verified"] = bool(shape is not None and not getattr(shape, "is_placeholder", False))
        for picture in iter_pictures(slide.shapes, image_hash):
            aspect = picture_aspect_check(picture, page)
            aspect_ratio_checks.append(aspect)
        content_checks.append(compare_content(expected_by_page[page], output_manifest_slide(slide, page)))
        out_of_bounds = [int(shape.shape_id) for shape in slide.shapes
                         if shape.left < -1000 or shape.top < -1000 or
                         shape.left + shape.width > reopened.slide_width + 1000 or
                         shape.top + shape.height > reopened.slide_height + 1000]
        bounds_checks.append({"page": page, "ok": not out_of_bounds, "out_of_bounds_shape_ids": out_of_bounds})

    os.replace(temporary, final)
    object_errors = [warning for warning in warnings if warning["type"] == "object_copy_failed"]
    placeholder_ok = all(item.get("verified", False) for page in page_records for item in page["object_map"])
    aspect_ratio_ok = all(item["ok"] for item in aspect_ratio_checks)
    source_geometry_ok = all(item["ok"] for item in geometry_checks)
    z_order_ok = all(item["ok"] for item in z_order_checks)
    core_ok = (all(item["ok"] for item in chain_checks + content_checks + bounds_checks) and
               source_geometry_ok and z_order_ok and placeholder_ok and aspect_ratio_ok and not object_errors)
    template_ok = all(item["ok"] for item in chain_checks) and not exceptions
    report = {"schema_version": "slide-adaptation-report/v1", "ok": core_ok,
              "status": "passed" if core_ok and not warnings else "partial" if core_ok else "failed",
              "case_id": mapping["case_id"], "presentation": "presentation.pptx", "presentation_sha256": sha256(final),
              "slide_count": len(reopened.slides), "expected_slide_count": len(source.slides),
              "source_sha256": sha256(source_path), "template_sha256": sha256(template_path),
              "source_canvas_emu": [int(source.slide_width), int(source.slide_height)],
              "output_canvas_emu": [int(reopened.slide_width), int(reopened.slide_height)],
              "chain_checks": chain_checks, "content_checks": content_checks, "bounds_checks": bounds_checks,
              "geometry_checks": geometry_checks, "z_order_checks": z_order_checks,
              "source_geometry_ok": source_geometry_ok, "z_order_ok": z_order_ok,
              "aspect_ratio_checks": aspect_ratio_checks, "aspect_ratio_ok": aspect_ratio_ok,
              "aspect_ratio_tolerance": 0.01,
              "inheritance_chain_ok": all(item["ok"] for item in chain_checks),
              "placeholder_map_ok": placeholder_ok,
              "scientific_content_unchanged": all(item["ok"] for item in content_checks),
              "shape_bounds_ok": all(item["ok"] for item in bounds_checks),
              "template_compliance": "passed" if template_ok else "partial",
              "exception_count": len(exceptions), "exceptions": exceptions,
              "fallback_count": len(exceptions), "overflow_count": None,
              "overflow_status": "not_evaluated_source_geometry_preserved", "warnings": warnings,
              "limitations": ["Source geometry and direct formatting are retained; visual overflow or overlap already present in the source is not automatically repaired.",
                              "Unconfirmed placeholder mappings remain editable local shapes with explicit exceptions.",
                              "Complex OLE, SmartArt, animation, and chart parts use the champion's relationship-preserving copy boundary; copy failures are explicit."],
              "fit_rule": "No source-object reflow, resizing, font fitting, direct font/color clearing, or scientific-image cropping; exact source EMU geometry and z-order are required."}
    mapping["pages"] = page_records
    mapping["policy"] = "Source geometry/content/z-order first; attach real target layout/master/theme and compatible placeholders only; retain unconfirmed mappings as recorded local exceptions."
    write_json(output_dir / "adaptation_map.json", mapping)
    write_json(output_dir / "adaptation_report.json", report)
    write_json(output_dir / "source_manifest.json", load_json(work_dir / "source_manifest.json"))
    write_json(output_dir / "template_inventory.json", load_json(work_dir / "template_inventory.json"))
    write_json(output_dir / "changes.json", {"schema_version": "slide-adaptation-changes/v1", "version": "v1.3.0",
                                             "tag": "slide-template-layout-adapter-v1.3.0",
                                             "source_preserved_at": str(work_dir / "last_valid_source.pptx"),
                                             "policy": "source_geometry_first_minimal_target_theme_adaptation", "pages": changes})
    print(json.dumps({"ok": report["ok"], "status": report["status"], "slides": report["slide_count"],
                      "exceptions": len(exceptions), "source_geometry_ok": source_geometry_ok,
                      "z_order_ok": z_order_ok, "scientific_content_unchanged": report["scientific_content_unchanged"]},
                     ensure_ascii=False, indent=2))
    return 0 if core_ok else 2
