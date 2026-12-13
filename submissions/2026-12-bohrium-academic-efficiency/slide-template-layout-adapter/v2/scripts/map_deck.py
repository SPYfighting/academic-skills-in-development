#!/usr/bin/env python3
"""Inventory real source slides and target masters/layouts, then plan every slide."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from contract import get_case_id, load_json, sha256, write_json

TITLE_TYPES = {"TITLE", "CENTER_TITLE"}
BODY_TYPES = {"BODY", "OBJECT", "TEXT"}
AUX_TYPES = {"DATE", "FOOTER", "SLIDE_NUMBER"}


def ph_type(shape):
    if not getattr(shape, "is_placeholder", False):
        return None
    try:
        return shape.placeholder_format.type.name
    except Exception:
        return str(shape.placeholder_format.type)


def ph_idx(shape):
    return int(shape.placeholder_format.idx) if getattr(shape, "is_placeholder", False) else None


def shape_text(shape):
    if getattr(shape, "has_text_frame", False):
        return shape.text_frame.text
    if getattr(shape, "has_table", False):
        return "\n".join(cell.text for row in shape.table.rows for cell in row.cells)
    return ""


def image_hash(shape):
    try:
        return hashlib.sha256(shape.image.blob).hexdigest()
    except Exception:
        return None


def paragraphs(shape):
    if getattr(shape, "has_text_frame", False):
        return [p.text for p in shape.text_frame.paragraphs]
    if getattr(shape, "has_table", False):
        return [p.text for row in shape.table.rows for cell in row.cells for p in cell.text_frame.paragraphs]
    if hasattr(shape, "shapes"):
        return [text for child in shape.shapes for text in paragraphs(child)]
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


def complex_kind(shape):
    """Inventory non-placeholder complex XML without promising universal support."""
    if getattr(shape, "is_placeholder", False):
        return None
    if getattr(shape, "has_chart", False):
        return "chart"
    for node in shape._element.iter():
        local = node.tag.rsplit("}", 1)[-1]
        uri = str(node.get("uri", ""))
        if local == "oleObj" or uri.endswith("/ole"):
            return "ole"
        if uri.endswith("/diagram") or local in {"relIds", "dataModel"}:
            return "smartart"
        if local in {"videoFile", "audioFile", "media"}:
            return "media"
    return None


def source_shape(shape, slide_height):
    kind = ph_type(shape)
    text = shape_text(shape)
    role = "auxiliary"
    if kind in TITLE_TYPES:
        role = "title"
    elif kind == "SUBTITLE":
        role = "subtitle"
    elif kind in BODY_TYPES:
        role = "body"
    elif kind == "PICTURE" or image_hash(shape):
        role = "picture"
    elif kind in AUX_TYPES:
        role = "auxiliary"
    elif text and getattr(shape, "top", slide_height) < slide_height * 0.22:
        role = "title_candidate"
    elif text:
        role = "text_candidate"
    return {
        "shape_id": int(shape.shape_id), "name": shape.name, "role": role,
        "placeholder_type": kind, "placeholder_idx": ph_idx(shape), "text": text,
        "paragraphs": paragraphs(shape), "image_sha256": image_hash(shape),
        "shape_type": str(getattr(shape, "shape_type", "unknown")), "complex_kind": complex_kind(shape),
        "bounds": {"left": int(getattr(shape, "left", 0)), "top": int(getattr(shape, "top", 0)),
                   "width": int(getattr(shape, "width", 0)), "height": int(getattr(shape, "height", 0))},
    }


def inventory_template(prs):
    records = []
    for master_index, master in enumerate(prs.slide_masters):
        for local_index, layout in enumerate(master.slide_layouts):
            placeholders = []
            for shape in layout.placeholders:
                placeholders.append({"idx": ph_idx(shape), "type": ph_type(shape), "name": shape.name,
                                     "left": int(shape.left), "top": int(shape.top),
                                     "width": int(shape.width), "height": int(shape.height)})
            records.append({"index": len(records), "master_index": master_index, "local_index": local_index,
                            "name": layout.name, "layout_partname": str(layout.part.partname),
                            "master_partname": str(master.part.partname), "placeholders": placeholders})
    return records


def slot(layout, types):
    candidates = [p for p in layout["placeholders"] if p["type"] in types]
    return sorted(candidates, key=lambda p: (p["idx"] if p["idx"] is not None else 9999))[0] if candidates else None


def select_layout(layouts, role, needs_picture, needs_subtitle):
    best, best_score = None, -10**9
    for layout in layouts:
        types = {p["type"] for p in layout["placeholders"]}
        name = layout["name"].lower()
        score = 0
        score += 6 if types & TITLE_TYPES else -8
        if role == "cover":
            score += 5 if "SUBTITLE" in types else 0
            score += 4 if any(word in name for word in ("title", "cover", "封面")) else 0
        elif role == "section":
            score += 4 if any(word in name for word in ("section", "章节")) else 0
        else:
            score += 4 if types & BODY_TYPES else -2
            score += 2 if any(word in name for word in ("content", "title and", "内容")) else 0
        if needs_picture:
            score += 7 if "PICTURE" in types else -1
        if needs_subtitle:
            score += 3 if "SUBTITLE" in types else 0
        score -= max(0, len(layout["placeholders"]) - 4)
        if score > best_score:
            best, best_score = layout, score
    return best


def source_manifest_slide(slide, page):
    texts, images = [], []
    for shape in slide.shapes:
        texts.extend(paragraphs(shape))
        images.extend(image_hashes(shape))
    text = "\n".join(texts)
    return {"page": page, "source_slide_id": int(slide.slide_id),
            "paragraphs": texts, "notes": notes_text(slide), "image_sha256": sorted(images),
            "numeric_tokens": re.findall(r"(?<![\w.])[-+]?\d+(?:\.\d+)?(?:%|\s?[A-Za-zμ°]+)?", text)}


def build_map(source_path, template_path, case_path, override_path=None):
    from pptx import Presentation
    source, template = Presentation(str(source_path)), Presentation(str(template_path))
    if not source.slides:
        raise ValueError("source deck has zero slides")
    layouts = inventory_template(template)
    if not layouts:
        raise ValueError("target template has no real slide layouts")
    overrides = load_json(override_path) if override_path else {}
    override_pages = {int(p["page_number"]): p for p in overrides.get("pages", [])}
    manifest = [source_manifest_slide(slide, index) for index, slide in enumerate(source.slides, 1)]
    pages = []
    for page_number, slide in enumerate(source.slides, 1):
        shapes = [source_shape(shape, source.slide_height) for shape in slide.shapes]
        if not any(s["role"] == "title" for s in shapes):
            candidates = [s for s in shapes if s["role"] == "title_candidate"]
            if candidates:
                sorted(candidates, key=lambda s: (s["bounds"]["top"], -len(s["text"])))[0]["role"] = "title"
        for shape in shapes:
            if shape["role"] == "title_candidate":
                shape["role"] = "text_candidate"
        role = "cover" if page_number == 1 else "closing" if page_number == len(source.slides) else "content"
        if any("section" in s["name"].lower() for s in shapes):
            role = "section"
        grouped = {name: [s["shape_id"] for s in shapes if s["role"] == name]
                   for name in ("title", "subtitle", "body", "picture")}
        grouped["body"] += [s["shape_id"] for s in shapes if s["role"] == "text_candidate" and not grouped["body"]]
        layout = select_layout(layouts, role, bool(grouped["picture"]), bool(grouped["subtitle"]))
        if page_number in override_pages:
            requested = override_pages[page_number].get("target_layout_index")
            matches = [item for item in layouts if item["index"] == requested]
            if not matches:
                raise ValueError(f"page {page_number}: target_layout_index {requested} does not exist")
            layout = matches[0]
        target_title, target_body = slot(layout, TITLE_TYPES), slot(layout, BODY_TYPES)
        target_subtitle, target_picture = slot(layout, {"SUBTITLE"}), slot(layout, {"PICTURE"})
        slots = []
        for content_role, ids, target in (("title", grouped["title"], target_title),
                                          ("subtitle", grouped["subtitle"], target_subtitle),
                                          ("body", grouped["body"], target_body),
                                          ("picture", grouped["picture"], target_picture)):
            if not ids:
                continue
            custom = (override_pages.get(page_number, {}).get("slots", {}).get(content_role) or {})
            idx = custom.get("target_idx", target["idx"] if target else None)
            actual = next((p for p in layout["placeholders"] if p["idx"] == idx), None)
            expected_types = {"title": TITLE_TYPES, "subtitle": {"SUBTITLE"}, "body": BODY_TYPES, "picture": {"PICTURE"}}[content_role]
            if actual and actual["type"] not in expected_types:
                raise ValueError(f"page {page_number}: placeholder idx {idx} type {actual['type']} is invalid for {content_role}")
            slots.append({"content_role": content_role, "source_shape_ids": ids,
                          "target_idx": idx, "target_type": actual["type"] if actual else None,
                          "mode": "placeholder" if actual else "editable_fallback",
                          "fallback_reason": None if actual else f"target layout has no compatible {content_role} placeholder"})
        handled = {sid for values in grouped.values() for sid in values}
        auxiliary = [s["shape_id"] for s in shapes if s["shape_id"] not in handled]
        pages.append({"page_number": page_number, "source_slide_id": int(slide.slide_id), "source_role": role,
                      "target_layout_index": layout["index"], "target_layout": layout["name"],
                      "target_layout_partname": layout["layout_partname"], "target_master_partname": layout["master_partname"],
                      "slots": slots, "auxiliary_source_shape_ids": auxiliary,
                      "complex_objects": [{"source_shape_id": shape["shape_id"], "kind": shape["complex_kind"]}
                                          for shape in shapes if shape.get("complex_kind")],
                      "selection_reason": "real layout scored by page role and required placeholder types; override applied when supplied"})
    case = load_json(case_path)
    mapping = {"schema_version": "slide-layout-map/v1", "case_id": get_case_id(case),
               "source_deck": str(Path(source_path).resolve()), "source_sha256": sha256(source_path),
               "target_template": str(Path(template_path).resolve()), "template_sha256": sha256(template_path),
               "source_slide_width": int(source.slide_width), "source_slide_height": int(source.slide_height),
               "target_slide_width": int(template.slide_width), "target_slide_height": int(template.slide_height),
               "page_count": len(pages), "pages": pages,
               "policy": "Every source slide maps to a real target layout; placeholder type+idx drive content transfer; missing slots become recorded editable fallbacks. Non-placeholder complex objects are inventoried; chart XML/relationships are verified after save, while other object types remain best-effort with explicit partial on failure."}
    return mapping, {"schema_version": "template-inventory/v1", "slide_width": int(template.slide_width),
                     "slide_height": int(template.slide_height), "layouts": layouts}, {
        "schema_version": "source-content-manifest/v1", "source_sha256": sha256(source_path),
        "slide_count": len(manifest), "slides": manifest,
        "comparison_rule": "Per-slide paragraph multiset, exact notes, image hashes, and numeric tokens must be preserved; no scientific rewriting."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--template", required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--overrides", help="optional human-reviewed page/layout/slot overrides")
    parser.add_argument("--work-dir", required=True)
    args = parser.parse_args(argv)
    try:
        mapping, inventory, manifest = build_map(args.source, args.template, args.case, args.overrides)
        work = Path(args.work_dir)
        write_json(work / "adaptation_map.json", mapping)
        write_json(work / "template_inventory.json", inventory)
        write_json(work / "source_manifest.json", manifest)
        print(json.dumps({"ok": True, "pages": len(mapping["pages"]), "layouts": len(inventory["layouts"]),
                          "fallback_slots": sum(s["mode"] == "editable_fallback" for p in mapping["pages"] for s in p["slots"])}, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        write_json(Path(args.work_dir) / "map_report.json", {"ok": False, "status": "failed", "error": f"{type(exc).__name__}: {exc}"})
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
