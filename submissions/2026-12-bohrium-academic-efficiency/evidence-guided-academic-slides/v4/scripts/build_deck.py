#!/usr/bin/env python3
"""Build an editable template-based deck from validated page evidence cards."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from contract import load_json, write_json
from deck_plan import infer_input_dir, validate_plan
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Pt

SLUG = "evidence-guided-academic-slides"
TAG = "evidence-guided-academic-slides-v1.3.0"
CLAIM_SHAPE_NAME = "EvidenceClaim"


def _placeholder_types(shape):
    return [shape.placeholder_format.type] if getattr(shape, "is_placeholder", False) else []


def _is_title(shape):
    return any(item in {PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.SUBTITLE}
               for item in _placeholder_types(shape))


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
    return _capture_style(shape)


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


def _estimated_lines(texts, width_pt, font_size):
    chars_per_line = max(1, int(width_pt / (font_size * 0.48)))
    return sum(max(1, math.ceil(len(str(text)) / chars_per_line)) for text in texts)


def _fit_font_size(texts, width, height, preferred=22, minimum=12, paragraph_space=4):
    """Choose a readable size without dropping or rewriting any source text."""
    width_pt, height_pt = max(1.0, width / 12700.0), max(1.0, height / 12700.0)
    for size in range(int(preferred), int(minimum) - 1, -1):
        lines = _estimated_lines(texts, width_pt, size)
        required = lines * size * 1.2 + max(0, len(texts) - 1) * paragraph_space
        if required <= height_pt:
            return size
    return int(minimum)


def _format_text_shape(shape, texts, style=None, preferred=22, minimum=12, bold=None, color=None):
    style = style or {}
    size = _fit_font_size(texts, shape.width, shape.height, preferred, minimum)
    text_frame = shape.text_frame
    text_frame.word_wrap = True
    text_frame.margin_left = text_frame.margin_right = Pt(7)
    text_frame.margin_top = text_frame.margin_bottom = Pt(5)
    for paragraph in text_frame.paragraphs:
        paragraph.space_after = Pt(4)
        paragraph.line_spacing = 1.05
        for run in paragraph.runs:
            run.font.name = style.get("name")
            run.font.size = Pt(size)
            run.font.bold = style.get("bold") if bold is None else bold
            run.font.italic = style.get("italic")
            if color is not None:
                run.font.color.rgb = color
    return size


def _set_claim(shape, text):
    """Keep the visible conclusion synchronized during v1-compatible local edits."""
    style = _capture_style(shape)
    shape.text_frame.text = str(text)
    _apply_style(shape, style)
    return style


def _add_claim_band(slide, page, left, top, width, height, style, preferred_size):
    band = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    band.name = CLAIM_SHAPE_NAME
    band.fill.solid()
    band.fill.fore_color.rgb = RGBColor(234, 242, 248)
    band.line.color.rgb = RGBColor(184, 207, 224)
    band.line.width = Pt(0.8)
    band.text_frame.text = page["claim"]
    band.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    size = _format_text_shape(band, [page["claim"]], style, preferred=preferred_size,
                              minimum=15, bold=True, color=RGBColor(25, 55, 78))
    return band, size


def _density_profile(page):
    bullets = [str(item) for item in page["bullets"]]
    return {
        "claim_characters": len(page["claim"]),
        "bullet_characters": sum(len(item) for item in bullets),
        "bullet_count": len(bullets),
        "explicit_line_breaks": sum(item.count("\n") for item in bullets),
        "has_source_figure": bool(page.get("figure_path")),
    }


def _layout_for(prs, page, template_mode):
    layouts = prs.slide_layouts
    if page.get("figure_path"):
        for layout in layouts:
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


def _fit_source_picture(picture, image_path, left, top, width, height):
    """Contain the real source image in the right column without crop/distortion."""
    from PIL import Image
    with Image.open(image_path) as image:
        pixel_width, pixel_height = image.size
    scale = min(float(width) / pixel_width, float(height) / pixel_height)
    picture_width, picture_height = int(pixel_width * scale), int(pixel_height * scale)
    picture.left = int(left + (width - picture_width) / 2)
    picture.top = int(top + (height - picture_height) / 2)
    picture.width, picture.height = picture_width, picture_height
    picture.crop_left = picture.crop_right = picture.crop_top = picture.crop_bottom = 0
    return picture


def _fill_slide(slide, page, prs, template_mode, page_number, warnings, template_styles=None):
    """Organize one unchanged evidence-backed page as conclusion / key values / source figure."""
    template_styles = template_styles or {}
    density = _density_profile(page)
    title_shape = next((shape for shape in slide.shapes if _is_title(shape)), None)
    body_shape = next((shape for shape in slide.shapes if _is_body(shape)), None)
    picture_shape = next((shape for shape in slide.shapes if _is_picture(shape)), None)
    width, height = prs.slide_width, prs.slide_height
    left, content_width = int(width * 0.065), int(width * 0.87)
    title_top, title_height = int(height * 0.05), int(height * 0.115)
    claim_top = int(height * 0.19)
    claim_fraction = 0.105 if density["claim_characters"] <= 85 else 0.135 if density["claim_characters"] <= 180 else 0.17
    claim_height = int(height * claim_fraction)
    content_top = claim_top + claim_height + int(height * 0.035)
    content_height = int(height * 0.91) - content_top

    if title_shape is None:
        warnings.append({"type": "placeholder_fallback", "placeholder": "title", "page": page_number,
                         "fallback": "editable textbox; template compliance partial"})
        title_shape = _add_textbox(slide, left, title_top, content_width, title_height, page["title"], 28)
    else:
        before, after = _set_title(title_shape, page["title"])
        if before is None and template_styles.get("title"):
            _apply_style(title_shape, template_styles["title"])
            after = _style_signature(title_shape)
        if before is not None and before != after:
            warnings.append({"type": "typography", "placeholder": "title", "page": page_number})
    title_shape.left, title_shape.top = left, title_top
    title_shape.width, title_shape.height = content_width, title_height
    title_style = template_styles.get("title") or _capture_style(title_shape) or {}
    title_size = title_style.get("size").pt if title_style.get("size") else 30
    title_size = _format_text_shape(title_shape, [page["title"]], title_style,
                                    preferred=min(32, int(title_size)), minimum=20,
                                    bold=True, color=RGBColor(25, 55, 78))

    body_style = template_styles.get("body") or _capture_style(body_shape) or {}
    claim_style = dict(body_style)
    claim_style["bold"] = True
    claim_preferred = 24 if density["claim_characters"] <= 85 else 21
    _, claim_size = _add_claim_band(slide, page, left, claim_top, content_width, claim_height,
                                    claim_style, claim_preferred)

    figure_fraction = 0.0
    if page.get("figure_path"):
        figure_fraction = 0.45 if density["bullet_characters"] <= 160 else 0.40 if density["bullet_characters"] <= 340 else 0.35
    gap = int(width * 0.035)
    figure_width = int(content_width * figure_fraction)
    body_width = content_width - figure_width - (gap if figure_width else 0)
    if body_shape is None:
        warnings.append({"type": "placeholder_fallback", "placeholder": "body", "page": page_number,
                         "fallback": "editable textbox; template compliance partial"})
        body_shape = _add_textbox(slide, left, content_top, body_width, content_height,
                                  "\n".join(str(item) for item in page["bullets"]), 22)
    else:
        before, after = _set_bullets(body_shape, page["bullets"])
        if before is None and template_styles.get("body"):
            _apply_style(body_shape, template_styles["body"])
            after = _style_signature(body_shape)
        if before is not None and before != after:
            warnings.append({"type": "typography", "placeholder": "body", "page": page_number})
    body_shape.left, body_shape.top = left, content_top
    body_shape.width, body_shape.height = body_width, content_height
    body_style = template_styles.get("body") or _capture_style(body_shape) or {}
    original_body_size = body_style.get("size").pt if body_style.get("size") else 22
    body_preferred = min(23, int(original_body_size))
    if density["bullet_characters"] > 340 or density["bullet_count"] > 5:
        body_preferred = min(body_preferred, 20)
    body_size = _format_text_shape(body_shape, [str(item) for item in page["bullets"]], body_style,
                                   preferred=body_preferred, minimum=12, color=RGBColor(35, 47, 56))

    picture_size = None
    if page.get("figure_path"):
        figure_left = left + body_width + gap
        figure_top, figure_height = content_top, content_height
        if picture_shape is not None:
            picture = picture_shape.insert_picture(str(page["figure_path"]))
        else:
            warnings.append({"type": "placeholder_fallback", "placeholder": "picture", "page": page_number,
                             "fallback": "source image inserted as editable picture; template compliance partial"})
            picture = slide.shapes.add_picture(str(page["figure_path"]), figure_left, figure_top, width=figure_width)
        _fit_source_picture(picture, str(page["figure_path"]), figure_left, figure_top, figure_width, figure_height)
        picture_size = {"left": int(picture.left), "top": int(picture.top),
                        "width": int(picture.width), "height": int(picture.height)}
    slide.notes_slide.notes_text_frame.text = page["notes"]
    return {"page": page_number, "page_id": page.get("page_id", f"p{page_number}"),
            "organization": "core_conclusion/key_values/source_figure", "density": density,
            "title_font_pt": title_size, "claim_font_pt": claim_size, "body_font_pt": body_size,
            "figure_width_fraction": round(figure_fraction, 3), "figure_bounds": picture_size,
            "source_text_preserved": True, "evidence_quotes_stacked_on_slide": False}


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
            font_size, found_size = 22.0, False
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    if run.font.size:
                        font_size, found_size = run.font.size.pt, True
                        break
                if found_size:
                    break
            width_pt, height_pt = max(1.0, shape.width / 12700.0), max(1.0, shape.height / 12700.0)
            chars_per_line = max(1, int(width_pt / (font_size * 0.48)))
            lines = sum(max(1, math.ceil(len(paragraph.text) / chars_per_line)) for paragraph in shape.text_frame.paragraphs)
            if lines * font_size * 1.2 > height_pt * 1.2:
                page_ok = False
        results.append(page_ok)
    return results


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def evidence_document(case_id, mapping):
    return {"schema_version": "page-evidence-cards/v1", "skill": SLUG, "tag": TAG, "case_id": case_id,
            "claim_gate": "v1-evidence-card-claim-gate", "pages": mapping}


def write_evidence_outputs(output_dir, case_id, mapping, evidence_index_path):
    output_dir = Path(output_dir)
    evidence_index_path = Path(evidence_index_path)
    shutil.copy2(evidence_index_path, output_dir / "evidence_index.json")
    manifest_path = evidence_index_path.parent / "figure_manifest.json"
    if manifest_path.is_file():
        shutil.copy2(manifest_path, output_dir / "figure_manifest.json")
    write_json(output_dir / "evidence_map.json", evidence_document(case_id, mapping))
    md = ["# Page-level evidence cards", "", "Synthetic or official status is inherited from the input; these cards do not certify scientific quality.", ""]
    for item in mapping:
        md.extend([f"## Page {item['page']} — {item['page_id']}", "", f"Claim: {item['claim']}", "",
                   f"Claim SHA-256: `{item['claim_sha256']}`", ""])
        for card in item["evidence_cards"]:
            md.append(f"- `{card.get('id')}` — {card.get('source')}, PDF page {card.get('page')}, {card.get('locator')}: “{card.get('quote')}”")
        md.append("")
    (output_dir / "evidence_map.md").write_text("\n".join(md), encoding="utf-8")


def build(plan_path, evidence_index_path, output_dir, template_path=None, starting_deck=None):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "presentation.pptx"
    output_path.unlink(missing_ok=True)
    plan, evidence_index = load_json(plan_path), load_json(evidence_index_path)
    figure_manifest = load_json(Path(evidence_index_path).parent / "figure_manifest.json")
    input_dir = infer_input_dir(plan_path, evidence_index_path)
    errors, warnings, mapping = validate_plan(plan, evidence_index, input_dir, figure_manifest)
    write_json(output_dir / "plan_validation.json", {"ok": not errors, "validation_mode": "v1-evidence-card-claim-gate",
                                                     "errors": errors, "warnings": warnings, "evidence_map": mapping})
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
    if starting_deck:
        prs, template_styles = Presentation(str(starting_deck)), _capture_template_styles(Presentation(str(starting_deck)))
    elif template_path:
        prs = Presentation(str(template_path))
        template_styles = _capture_template_styles(prs)
        if prs.slides:
            warnings.append({"type": "template_rebuild", "page": 0,
                             "fallback": "v0 skeleton removes sample slides and uses the original master layouts; not a v1 innovation"})
        _remove_all_slides(prs)
    else:
        prs, template_styles = Presentation(), {}
    if starting_deck and len(prs.slides) > len(plan["pages"]):
        raise ValueError("starting deck has more slides than plan; isolate extras before saving")
    changes, visual_organization = [], []
    for index, page in enumerate(plan["pages"]):
        if index < len(prs.slides):
            slide, action = prs.slides[index], "edited_existing"
        else:
            slide, action = prs.slides.add_slide(_layout_for(prs, page, template_mode)), "added_from_layout"
        visual_organization.append(_fill_slide(slide, page, prs, template_mode, index + 1, warnings, template_styles))
        changes.append({"page": index + 1, "page_id": page.get("page_id", f"p{index+1}"), "action": action})
    if len(prs.slides) != len(plan["pages"]):
        raise ValueError("slide count does not match plan")
    prs.save(str(output_path))
    deck_hash = file_sha256(output_path)
    write_evidence_outputs(output_dir, authoritative_case_id, mapping, evidence_index_path)
    write_json(output_dir / "changes.json", {"schema_version": "slide-changes/v1", "version_id": "v1",
                                              "parent_version": None, "template": str(template_path) if template_path else None,
                                              "starting_deck": str(starting_deck) if starting_deck else None,
                                              "slides": changes, "warnings": warnings})
    write_json(output_dir / "versions.json", {"schema_version": "deck-versions/v1", "current_version": "v1",
                                               "versions": [{"version_id": "v1", "parent_version": None,
                                                             "deck_sha256": deck_hash, "file": "presentation.pptx",
                                                             "reason": "initial evidence-validated build"}]})
    reopened = Presentation(str(output_path))
    typography_ok = not any(item.get("type") == "typography" for item in warnings)
    blocking = [item for item in warnings if item.get("type") in {"placeholder_fallback", "typography"}]
    text_fit = _text_fit_by_page(reopened)
    report = {"ok": len(reopened.slides) == len(plan["pages"]), "case_id": authoritative_case_id,
              "version_id": "v1", "deck_sha256": deck_hash, "slide_count": len(reopened.slides),
              "expected_slide_count": len(plan["pages"]), "warnings": warnings,
              "template_compliance": "partial" if blocking else "passed", "typography_ok": typography_ok,
              "shape_bounds_ok": _shape_bounds_ok(reopened), "text_fit_by_page": text_fit, "text_fit_ok": all(text_fit),
              "notes_count": sum(1 for slide in reopened.slides if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip()),
              "visual_organization": visual_organization,
              "evidence_index": "evidence_index.json", "evidence_cards": len(mapping), "versions": "versions.json"}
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
