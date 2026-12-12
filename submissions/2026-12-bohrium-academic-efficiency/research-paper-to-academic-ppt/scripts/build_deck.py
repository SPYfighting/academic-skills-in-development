#!/usr/bin/env python3
"""Build an editable, template-native deck from an evidence-first page contract."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from contract import load_json, write_json
from deck_plan import infer_input_dir, resolve_figure_path, validate_plan
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.util import Pt


def _placeholder_types(shape):
    if not getattr(shape, "is_placeholder", False):
        return []
    return [shape.placeholder_format.type]


def _is_title(shape):
    return any(item in {PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.SUBTITLE} for item in _placeholder_types(shape))


def _is_body(shape):
    return any(item in {PP_PLACEHOLDER.BODY, PP_PLACEHOLDER.OBJECT} for item in _placeholder_types(shape))


def _is_picture(shape):
    return PP_PLACEHOLDER.PICTURE in _placeholder_types(shape)


def _capture_style(shape):
    try:
        for paragraph in shape.text_frame.paragraphs:
            for run in paragraph.runs:
                return {"name": run.font.name, "size": run.font.size, "bold": run.font.bold, "italic": run.font.italic}
    except Exception:
        pass
    return None


def _apply_style(shape, style):
    if not style:
        return
    for paragraph in shape.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.name = style.get("name")
            run.font.size = style.get("size")
            run.font.bold = style.get("bold")
            run.font.italic = style.get("italic")


def _style_signature(shape):
    try:
        for paragraph in shape.text_frame.paragraphs:
            for run in paragraph.runs:
                return {"name": run.font.name, "size": run.font.size, "bold": run.font.bold, "italic": run.font.italic}
    except Exception:
        pass
    return None


def _set_title(shape, text):
    style = _capture_style(shape)
    shape.text_frame.text = text
    _apply_style(shape, style)
    return style, _style_signature(shape)


def _set_bullets(shape, bullets):
    style = _capture_style(shape)
    text_frame = shape.text_frame
    text_frame.clear()
    for index, bullet in enumerate(bullets):
        paragraph = text_frame.paragraphs[0] if index == 0 else text_frame.add_paragraph()
        paragraph.text = str(bullet)
        paragraph.level = 0
    _apply_style(shape, style)
    return style, _style_signature(shape)


def _add_textbox(slide, left, top, width, height, text, size=24):
    box = slide.shapes.add_textbox(left, top, width, height)
    box.text_frame.text = text
    for paragraph in box.text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(size)
    return box


def _layout_for(prs, page, template_mode):
    layouts = prs.slide_layouts
    if page.get("figure_path"):
        for index, layout in enumerate(layouts):
            if any(_is_picture(shape) for shape in layout.placeholders):
                return layout
    index = int(page.get("layout_index", 1 if template_mode else 0))
    if index < 0 or index >= len(layouts):
        raise ValueError(f"layout_index {index} out of range")
    return layouts[index]


def _remove_all_slides(prs):
    for slide_id in list(prs.slides._sldIdLst):
        prs.part.drop_rel(slide_id.rId)
        prs.slides._sldIdLst.remove(slide_id)


def _capture_template_styles(prs):
    styles = {"title": {"name": None, "size": Pt(40), "bold": True, "italic": None},
              "body": {"name": None, "size": Pt(22), "bold": None, "italic": None}}
    if not prs.slides:
        return styles
    for shape in prs.slides[0].shapes:
        if _is_title(shape) and _capture_style(shape):
            styles["title"] = _capture_style(shape)
        if _is_body(shape) and _capture_style(shape):
            styles["body"] = _capture_style(shape)
    return styles


def _fill_slide(slide, page, prs, template_mode, page_number, warnings, template_styles=None):
    template_styles = template_styles or {}
    title_shape = next((shape for shape in slide.shapes if _is_title(shape)), None)
    body_shape = next((shape for shape in slide.shapes if _is_body(shape)), None)
    picture_shape = next((shape for shape in slide.shapes if _is_picture(shape)), None)
    if title_shape is None:
        warnings.append({"type": "placeholder_fallback", "placeholder": "title", "page": page_number,
                         "fallback": "textbox at 8%/8%, 84%/18%"})
        title_shape = _add_textbox(slide, prs.slide_width * 0.08, prs.slide_height * 0.08,
                                   prs.slide_width * 0.84, prs.slide_height * 0.18, page["title"], 28)
    else:
        before, after = _set_title(title_shape, page["title"])
        if before is None and template_styles.get("title"):
            _apply_style(title_shape, template_styles["title"])
            after = _style_signature(title_shape)
        if before is not None and before != after:
            warnings.append({"type": "typography", "placeholder": "title", "page": page_number,
                             "before": before, "after": after})
    if body_shape is None:
        warnings.append({"type": "placeholder_fallback", "placeholder": "body", "page": page_number,
                         "fallback": "textbox at 8%/32%, 84%/55%"})
        body_shape = _add_textbox(slide, prs.slide_width * 0.08, prs.slide_height * 0.32,
                                  prs.slide_width * 0.84, prs.slide_height * 0.55,
                                  "\n".join(str(item) for item in page["bullets"]), 22)
    else:
        before, after = _set_bullets(body_shape, page["bullets"])
        if before is None and template_styles.get("body"):
            _apply_style(body_shape, template_styles["body"])
            after = _style_signature(body_shape)
        if before is not None and before != after:
            warnings.append({"type": "typography", "placeholder": "body", "page": page_number,
                             "before": before, "after": after})
    if page.get("figure_path") and body_shape is not None:
        body_shape.left = int(prs.slide_width * 0.08)
        body_shape.top = int(prs.slide_height * 0.32)
        body_shape.width = int(prs.slide_width * 0.52)
        body_shape.height = int(prs.slide_height * 0.55)
        title_shape.left = int(prs.slide_width * 0.08)
        title_shape.top = int(prs.slide_height * 0.08)
        title_shape.width = int(prs.slide_width * 0.84)
        title_shape.height = int(prs.slide_height * 0.22)
    if page.get("figure_path"):
        if picture_shape is not None:
            picture_shape.insert_picture(str(page["figure_path"]))
        else:
            warnings.append({"type": "placeholder_fallback", "placeholder": "picture", "page": page_number,
                             "fallback": "free picture at 58%/30%, 36% width"})
            slide.shapes.add_picture(str(page["figure_path"]), prs.slide_width * 0.58, prs.slide_height * 0.30,
                                     width=prs.slide_width * 0.36)
    notes = slide.notes_slide.notes_text_frame
    notes.text = page["notes"]


def _shape_bounds_ok(prs):
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.left < 0 or shape.top < 0 or shape.left + shape.width > prs.slide_width + 1000 or shape.top + shape.height > prs.slide_height + 1000:
                return False
    return True


def _text_fit_by_page(prs):
    results = []
    for slide in prs.slides:
        page_ok = True
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False) or not shape.text.strip():
                continue
            font_size = 22.0
            found_size = False
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    if run.font.size:
                        font_size = run.font.size.pt
                        found_size = True
                        break
                if found_size:
                    break
            width_pt = max(1.0, shape.width / 12700.0)
            height_pt = max(1.0, shape.height / 12700.0)
            chars_per_line = max(1, int(width_pt / (font_size * 0.48)))
            lines = sum(max(1, math.ceil(len(paragraph.text) / chars_per_line)) for paragraph in shape.text_frame.paragraphs)
            if lines * font_size * 1.2 > height_pt * 1.2:
                page_ok = False
        results.append(page_ok)
    return results


def build(plan_path, evidence_index_path, output_dir, template_path=None, starting_deck=None):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "presentation.pptx"
    output_path.unlink(missing_ok=True)
    plan, evidence_index = load_json(plan_path), load_json(evidence_index_path)
    input_dir = infer_input_dir(plan_path, evidence_index_path)
    errors, warnings, mapping = validate_plan(plan, evidence_index, input_dir)
    if errors:
        raise ValueError("; ".join(errors))
    authoritative_case_id = str(evidence_index.get("case_id") or plan.get("case_id") or "unknown-case")
    if str(plan.get("case_id", "")) != authoritative_case_id:
        warnings.append({"type": "case_id_mismatch", "plan_case_id": plan.get("case_id"),
                         "authoritative_case_id": authoritative_case_id})
    for page, page_map in zip(plan["pages"], mapping):
        if page_map.get("resolved_figure_path"):
            page["figure_path"] = page_map["resolved_figure_path"]
    template_mode = bool(template_path or starting_deck)
    template_styles = {}
    if starting_deck:
        prs = Presentation(str(starting_deck))
        template_styles = _capture_template_styles(prs)
    elif template_path:
        prs = Presentation(str(template_path))
        template_styles = _capture_template_styles(prs)
        if prs.slides:
            warnings.append({"type": "template_rebuild", "page": 0,
                             "fallback": "removed template sample slides and rebuilt from master layouts"})
        _remove_all_slides(prs)
    else:
        prs = Presentation()
    if starting_deck and len(prs.slides) > len(plan["pages"]):
        raise ValueError(f"starting deck has {len(prs.slides)} slides but plan has {len(plan['pages'])}; remove or isolate extra slides before saving")
    changes = []
    for index, page in enumerate(plan["pages"]):
        if index < len(prs.slides):
            slide = prs.slides[index]
            action = "edited_existing"
        else:
            slide = prs.slides.add_slide(_layout_for(prs, page, template_mode))
            action = "added_from_layout"
        _fill_slide(slide, page, prs, template_mode, index + 1, warnings, template_styles)
        changes.append({"page": index + 1, "page_id": page.get("page_id", page.get("id", f"p{index+1}")), "action": action})
    if len(prs.slides) != len(plan["pages"]):
        raise ValueError(f"slide count {len(prs.slides)} does not match plan {len(plan['pages'])}")
    prs.save(str(output_path))
    shutil.copy2(evidence_index_path, output_dir / "evidence_index.json")
    write_json(output_dir / "evidence_map.json", {"case_id": authoritative_case_id, "pages": mapping})
    md = ["# Page-level evidence map", ""]
    for item in mapping:
        md.append(f"- Page {item['page']} ({item['page_id']}): {item['claim']} — evidence: {', '.join(item['evidence_ids'])}")
    (output_dir / "evidence_map.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    write_json(output_dir / "changes.json", {"template": str(template_path) if template_path else None,
                                              "starting_deck": str(starting_deck) if starting_deck else None,
                                              "slides": changes, "warnings": warnings})
    reopened = Presentation(str(output_path))
    typography_ok = not any(item.get("type") == "typography" for item in warnings)
    blocking_warnings = [item for item in warnings if item.get("type") in {"placeholder_fallback", "typography"}]
    template_compliance = "partial" if blocking_warnings else "passed"
    report = {"ok": len(reopened.slides) == len(plan["pages"]), "case_id": authoritative_case_id,
              "slide_count": len(reopened.slides),
              "expected_slide_count": len(plan["pages"]), "warnings": warnings,
              "template_compliance": template_compliance, "typography_ok": typography_ok,
              "shape_bounds_ok": _shape_bounds_ok(reopened),
              "text_fit_by_page": _text_fit_by_page(reopened),
              "text_fit_ok": all(_text_fit_by_page(reopened)),
              "notes_count": sum(1 for slide in reopened.slides if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip()),
              "evidence_index": "evidence_index.json"}
    write_json(output_dir / "deck_build_report.json", report)
    print(json.dumps({"ok": report["ok"], "output": str(output_path), **report}, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--evidence-index", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--template")
    parser.add_argument("--starting-deck")
    args = parser.parse_args(argv)
    output_path = Path(args.output_dir) / "presentation.pptx"
    try:
        return build(args.plan, args.evidence_index, args.output_dir, args.template, args.starting_deck)
    except Exception as exc:
        output_path.unlink(missing_ok=True)
        report = {"ok": False, "errors": [f"{type(exc).__name__}: {exc}"], "warnings": []}
        write_json(Path(args.output_dir) / "deck_build_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
