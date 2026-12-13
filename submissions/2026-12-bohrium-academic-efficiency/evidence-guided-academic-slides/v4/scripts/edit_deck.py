#!/usr/bin/env python3
"""Edit one slide's text/notes while retaining evidence and non-target objects."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from build_deck import (CLAIM_SHAPE_NAME, _capture_style, _density_profile, _format_text_shape, _is_body, _is_title,
                        _set_bullets, _set_claim, _set_title, _shape_bounds_ok, _text_fit_by_page,
                        evidence_document, file_sha256, write_evidence_outputs)
from contract import load_json, write_json
from deck_plan import infer_input_dir, validate_plan
from pptx import Presentation
from pptx.dml.color import RGBColor


def shape_signature(shape):
    record = {"id": shape.shape_id, "name": shape.name, "type": str(shape.shape_type),
              "left": int(shape.left), "top": int(shape.top), "width": int(shape.width), "height": int(shape.height)}
    if getattr(shape, "has_text_frame", False):
        record["text"] = shape.text
    if getattr(shape, "is_placeholder", False):
        record["placeholder"] = str(shape.placeholder_format.type)
    try:
        record["image_sha256"] = hashlib.sha256(shape.image.blob).hexdigest()
    except (AttributeError, ValueError):
        pass
    return record


def slide_signature(slide):
    notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
    return {"shapes": [shape_signature(shape) for shape in slide.shapes], "notes": notes}


def deck_signatures(prs):
    return [slide_signature(slide) for slide in prs.slides]


def find_text_shape(slide, base_page, kind):
    predicate = _is_title if kind == "title" else _is_body
    shape = next((item for item in slide.shapes if predicate(item)), None)
    if shape is not None:
        return shape
    expected = base_page["title"] if kind == "title" else "\n".join(str(item) for item in base_page["bullets"])
    return next((item for item in slide.shapes if getattr(item, "has_text_frame", False) and item.text == expected), None)


def candidate_path(output_dir):
    return Path(output_dir) / "presentation.candidate.tmp.pptx"


def _edit_impl(base_deck, base_plan_path, updated_plan_path, evidence_index_path, target_page_id, output_dir):
    base_deck, output_dir = Path(base_deck).resolve(), Path(output_dir).resolve()
    if output_dir == base_deck.parent:
        raise ValueError("local edit requires a new output directory so the parent version remains recoverable")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "presentation.pptx"
    temporary = candidate_path(output_dir)
    output_path.unlink(missing_ok=True)
    temporary.unlink(missing_ok=True)
    base_plan, plan = load_json(base_plan_path), load_json(updated_plan_path)
    evidence_index = load_json(evidence_index_path)
    figure_manifest = load_json(Path(evidence_index_path).parent / "figure_manifest.json")
    input_dir = infer_input_dir(updated_plan_path, evidence_index_path)
    errors, warnings, mapping = validate_plan(plan, evidence_index, input_dir, figure_manifest)
    write_json(output_dir / "plan_validation.json", {"ok": not errors, "validation_mode": "v1-evidence-card-claim-gate",
                                                     "errors": errors, "warnings": warnings, "evidence_map": mapping})
    if errors:
        raise ValueError("; ".join(errors))
    if len(base_plan.get("pages", [])) != len(plan.get("pages", [])):
        raise ValueError("local edit cannot add/remove/reorder slides")
    indices = [index for index, page in enumerate(plan["pages"]) if page.get("page_id") == target_page_id]
    if len(indices) != 1:
        raise ValueError("target_page_id must identify exactly one page")
    target_index = indices[0]
    for index, (before, after) in enumerate(zip(base_plan["pages"], plan["pages"])):
        if index != target_index and before != after:
            raise ValueError(f"non-target plan page changed: {before.get('page_id')}")
    before, after = base_plan["pages"][target_index], plan["pages"][target_index]
    for key in ("figure_path", "figure_ids", "layout_index"):
        if before.get(key) != after.get(key):
            raise ValueError(f"v1 local text edit cannot change {key}; preserve the original asset/layout binding")
    if not set(before.get("evidence_ids", [])).issubset(set(after.get("evidence_ids", []))):
        raise ValueError("local edit must retain all previous evidence IDs; evidence removal/detachment is not allowed")
    old_cards = {str(item.get("id")): item for item in base_plan.get("evidence", [])}
    new_cards = {str(item.get("id")): item for item in plan.get("evidence", [])}
    for evidence_id, card in old_cards.items():
        if new_cards.get(evidence_id) != card:
            raise ValueError(f"existing evidence card changed during local edit: {evidence_id}")
    prs = Presentation(str(base_deck))
    if len(prs.slides) != len(plan["pages"]):
        raise ValueError("base deck and plan slide counts differ")
    before_signatures = deck_signatures(prs)
    slide = prs.slides[target_index]
    title_shape, body_shape = find_text_shape(slide, before, "title"), find_text_shape(slide, before, "body")
    if title_shape is None or body_shape is None:
        raise ValueError("target title/body shape could not be located; refusing global reconstruction")
    _set_title(title_shape, after["title"])
    title_style = _capture_style(title_shape)
    title_font_size = _format_text_shape(title_shape, [after["title"]], title_style,
                                         preferred=int(title_style["size"].pt) if title_style.get("size") else 30,
                                         minimum=20, color=RGBColor(25, 55, 78))
    _set_bullets(body_shape, after["bullets"])
    body_style = _capture_style(body_shape)
    body_font_size = _format_text_shape(body_shape, [str(item) for item in after["bullets"]], body_style,
                                        preferred=int(body_style["size"].pt) if body_style.get("size") else 22,
                                        minimum=12, color=RGBColor(35, 47, 56))
    claim_shape = next((item for item in slide.shapes if item.name == CLAIM_SHAPE_NAME), None)
    claim_font_size = None
    if claim_shape is not None:
        _set_claim(claim_shape, after["claim"])
        claim_style = _capture_style(claim_shape)
        claim_font_size = _format_text_shape(claim_shape, [after["claim"]], claim_style,
                                             preferred=int(claim_style["size"].pt) if claim_style.get("size") else 22,
                                             minimum=15, color=RGBColor(25, 55, 78))
    slide.notes_slide.notes_text_frame.text = after["notes"]
    try:
        prs.save(str(temporary))
        reopened = Presentation(str(temporary))
        after_signatures = deck_signatures(reopened)
        non_target_unchanged = all(before_signatures[index] == after_signatures[index]
                                   for index in range(len(plan["pages"])) if index != target_index)
        if not non_target_unchanged:
            raise ValueError("non-target slide semantic objects changed; edited deck is not accepted")
        os.replace(temporary, output_path)
    finally:
        temporary.unlink(missing_ok=True)
    base_output = base_deck.parent
    base_versions = load_json(base_output / "versions.json")
    version_number = len(base_versions.get("versions", [])) + 1
    version_id = f"v{version_number}"
    deck_hash = file_sha256(output_path)
    versions = list(base_versions.get("versions", []))
    versions.append({"version_id": version_id, "parent_version": base_versions.get("current_version", "v1"),
                     "deck_sha256": deck_hash, "file": "presentation.pptx", "target_page": target_page_id,
                     "reason": "local text/notes edit with retained evidence"})
    write_json(output_dir / "versions.json", {"schema_version": "deck-versions/v1", "current_version": version_id,
                                               "versions": versions})
    case_id = str(evidence_index.get("case_id") or plan.get("case_id") or "unknown-case")
    write_evidence_outputs(output_dir, case_id, mapping, evidence_index_path)
    base_changes = load_json(base_output / "changes.json") if (base_output / "changes.json").is_file() else {"slides": [], "warnings": []}
    edit_record = {"version_id": version_id, "parent_version": base_versions.get("current_version", "v1"),
                   "page": target_index + 1, "page_id": target_page_id, "action": "local_text_notes_edit",
                   "before_claim": before.get("claim"), "after_claim": after.get("claim"),
                   "before_evidence_ids": before.get("evidence_ids"), "after_evidence_ids": after.get("evidence_ids"),
                   "evidence_preserved": True, "non_target_unchanged": True}
    changes = dict(base_changes)
    changes.update({"version_id": version_id, "parent_version": base_versions.get("current_version", "v1"),
                    "local_edit": edit_record})
    write_json(output_dir / "changes.json", changes)
    base_build = load_json(base_output / "deck_build_report.json")
    text_fit = _text_fit_by_page(reopened)
    build_report = dict(base_build)
    build_report.update({"ok": True, "version_id": version_id, "deck_sha256": deck_hash,
                         "slide_count": len(reopened.slides), "expected_slide_count": len(plan["pages"]),
                         "shape_bounds_ok": _shape_bounds_ok(reopened), "text_fit_by_page": text_fit,
                         "text_fit_ok": all(text_fit), "last_action": "local_text_notes_edit"})
    if isinstance(build_report.get("visual_organization"), list) and target_index < len(build_report["visual_organization"]):
        build_report["visual_organization"][target_index].update({
            "density": _density_profile(after), "title_font_pt": title_font_size,
            "claim_font_pt": claim_font_size, "body_font_pt": body_font_size})
    write_json(output_dir / "deck_build_report.json", build_report)
    report = {"ok": True, "version_id": version_id, "parent_version": base_versions.get("current_version", "v1"),
              "target_page": target_page_id, "evidence_preserved": True, "non_target_unchanged": True,
              "before_non_target_sha256": hashlib.sha256(json.dumps([before_signatures[i] for i in range(len(plan["pages"])) if i != target_index], sort_keys=True).encode("utf-8")).hexdigest(),
              "after_non_target_sha256": hashlib.sha256(json.dumps([after_signatures[i] for i in range(len(plan["pages"])) if i != target_index], sort_keys=True).encode("utf-8")).hexdigest(),
              "deck_sha256": deck_hash}
    write_json(output_dir / "edit_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def edit(base_deck, base_plan_path, updated_plan_path, evidence_index_path, target_page_id, output_dir):
    """Promote only a validated candidate; never leave an accepted-looking deck on failure."""
    try:
        return _edit_impl(base_deck, base_plan_path, updated_plan_path, evidence_index_path, target_page_id, output_dir)
    except Exception:
        base_deck, output_dir = Path(base_deck).resolve(), Path(output_dir).resolve()
        if output_dir != base_deck.parent:
            (output_dir / "presentation.pptx").unlink(missing_ok=True)
            candidate_path(output_dir).unlink(missing_ok=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-deck", required=True)
    parser.add_argument("--base-plan", required=True)
    parser.add_argument("--updated-plan", required=True)
    parser.add_argument("--evidence-index", required=True)
    parser.add_argument("--target-page", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args(argv)
    try:
        return edit(args.base_deck, args.base_plan, args.updated_plan, args.evidence_index, args.target_page, args.output_dir)
    except Exception as exc:
        report = {"ok": False, "errors": [f"{type(exc).__name__}: {exc}"], "evidence_preserved": False}
        write_json(Path(args.output_dir) / "edit_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
