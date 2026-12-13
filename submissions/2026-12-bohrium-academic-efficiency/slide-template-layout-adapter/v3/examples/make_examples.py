#!/usr/bin/env python3
"""Generate an authorized synthetic source deck, target template, and figure for local testing."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt


def figure(path):
    image = Image.new("RGB", (1000, 560), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((80, 50, 940, 470), outline="#294861", width=4)
    draw.line((120, 420, 890, 420), fill="#294861", width=4)
    draw.line((120, 420, 120, 90), fill="#294861", width=4)
    points = [(160, 380), (320, 340), (480, 290), (640, 210), (820, 125)]
    draw.line(points, fill="#0072B2", width=10)
    for point in points:
        draw.ellipse((point[0] - 10, point[1] - 10, point[0] + 10, point[1] + 10), fill="#D55E00")
    draw.text((120, 495), "Synthetic Figure 1 | values are fixtures, not experimental data", fill="#222222")
    image.save(path)


def add_notes(slide, page):
    slide.notes_slide.notes_text_frame.text = f"Speaker note page {page}: retain the transition and source boundary; synthetic fixture only."


def set_runs(paragraph, parts):
    """Create visible text plus local scientific/emphasis formatting for the fixture."""
    paragraph.clear()
    for part in parts:
        run = paragraph.add_run()
        run.text = part["text"]
        run.font.bold = part.get("bold")
        run.font.italic = part.get("italic")
        run.font.underline = part.get("underline")
        if part.get("baseline") is not None:
            run._r.get_or_add_rPr().set("baseline", str(part["baseline"]))
        if part.get("symbol"):
            symbol = OxmlElement("a:sym")
            symbol.set("typeface", part["symbol"])
            run._r.get_or_add_rPr().append(symbol)


def apply_conflicting_source_style(slide):
    """Deliberately conflict with the target theme so normalization is observable."""
    for shape in slide.shapes:
        if not getattr(shape, "has_text_frame", False):
            continue
        is_title = getattr(shape, "is_placeholder", False) and shape.placeholder_format.type.name in {"TITLE", "CENTER_TITLE"}
        for paragraph in shape.text_frame.paragraphs:
            paragraph.font.name = "Arial"
            paragraph.font.size = Pt(26 if is_title else 18)
            paragraph.font.color.rgb = RGBColor(180, 30, 30)
            for run in paragraph.runs:
                run.font.name = "Arial"
                run.font.size = Pt(26 if is_title else 18)
                run.font.color.rgb = RGBColor(180, 30, 30)


def make_source(path, figure_path):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(10), Inches(7.5)
    slides = [
        ("Synthetic enzyme study", "Template adaptation fixture | Source: synthetic-material S1, section 1"),
        ("Research question", "Does the synthetic response change under condition B?\nSource: S1, section 2, paragraph 1.\nUncertainty: fixture text; no biological conclusion."),
        ("A deliberately long synthetic title about preserving a measured 12.5% response while adapting the complete presentation to a new master",
         "Response increased by 12.5% (n = 3).\nSource: S1, Table 1, row 2.\nUncertainty: values are synthetic and must not be generalized."),
        ("Figure 1 remains associated with its caption", "Figure 1. Synthetic response by condition.\nSource: S1, Figure 1 and caption.\nUncertainty: illustrative fixture only."),
        ("Methods and limitations", "Condition B was compared with condition A in the fixture.\nSource: S1, section 3, Methods.\nUncertainty: no experiment was performed."),
        ("Conclusion and source boundary", "The synthetic observation is retained without extrapolation.\nSource: S1, section 5.\nUncertainty: no official scientific claim."),
    ]
    for index, (title, body) in enumerate(slides, 1):
        if index == 1:
            slide = prs.slides.add_slide(prs.slide_layouts[0])
            slide.shapes.title.text = title
            slide.placeholders[1].text = body
        else:
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            slide.shapes.title.text = title
            slide.placeholders[1].text = body
            if index == 4:
                slide.shapes.add_picture(str(figure_path), Inches(5.4), Inches(1.55), width=Inches(4.1))
        if index == 2:
            set_runs(slide.placeholders[1].text_frame.paragraphs[0], [
                {"text": "Does the synthetic response change under "},
                {"text": "condition B", "bold": True, "italic": True, "underline": True},
                {"text": "?"},
            ])
        if index == 5:
            paragraph = slide.placeholders[1].text_frame.add_paragraph()
            set_runs(paragraph, [
                {"text": "Formatted notation: H"}, {"text": "2", "baseline": -25000}, {"text": "O and E = mc"},
                {"text": "2", "baseline": 30000}, {"text": "; "}, {"text": "bold emphasis", "bold": True},
                {"text": "; symbol "}, {"text": "∑", "symbol": "Symbol"}, {"text": "."},
            ])
        if index == 6:
            local = slide.shapes.add_textbox(Inches(0.6), Inches(6.55), Inches(8.6), Inches(0.35))
            local.text = "Local source textbox: direct red Arial must inherit target theme."
        apply_conflicting_source_style(slide)
        add_notes(slide, index)
    prs.save(path)


def make_template(path):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    navy, accent = RGBColor(31, 58, 82), RGBColor(0, 114, 178)
    prs.slide_master.background.fill.solid()
    prs.slide_master.background.fill.fore_color.rgb = RGBColor(248, 250, 252)
    for layout in prs.slide_layouts:
        if layout.name == "Picture with Caption":
            for shape in layout.placeholders:
                kind = shape.placeholder_format.type.name
                if kind == "TITLE":
                    shape.left, shape.top, shape.width, shape.height = Inches(0.7), Inches(5.0), Inches(11.9), Inches(0.78)
                elif kind == "BODY":
                    shape.left, shape.top, shape.width, shape.height = Inches(0.7), Inches(5.82), Inches(11.9), Inches(1.12)
                elif kind == "PICTURE":
                    shape.left, shape.top, shape.width, shape.height = Inches(2.65), Inches(0.55), Inches(8.0), Inches(4.25)
        for shape in layout.placeholders:
            if not getattr(shape, "has_text_frame", False):
                continue
            for paragraph in shape.text_frame.paragraphs:
                paragraph.font.name = "Liberation Sans"
                paragraph.font.color.rgb = navy
                if shape.placeholder_format.type.name in {"TITLE", "CENTER_TITLE"}:
                    paragraph.font.size = Pt(30)
                else:
                    paragraph.font.size = Pt(20)
    sample = prs.slides.add_slide(prs.slide_layouts[6])
    bar = sample.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.16))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    footer = sample.shapes.add_textbox(Inches(0.5), Inches(7.08), Inches(12.2), Inches(0.25))
    footer.text = "Synthetic target template | inherited layout footer"
    footer.text_frame.paragraphs[0].font.size = Pt(10)
    footer.text_frame.paragraphs[0].font.color.rgb = navy
    for layout in prs.slide_layouts:
        for shape in (bar, footer):
            layout.shapes._spTree.insert_element_before(copy.deepcopy(shape._element), "p:extLst")
    prs.save(path)


def make_examples(output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    figure_path = output_dir / "synthetic_figure.png"
    figure(figure_path)
    make_source(output_dir / "source_deck.pptx", figure_path)
    make_template(output_dir / "target_template.pptx")
    case = {"case_id": "synthetic-layout-adaptation-001",
            "source_deck": "source_deck.pptx", "target_template": "target_template.pptx",
            "output_contract": {"fields": ["case_id", "status", "presentation", "adaptation_map", "render_report",
                                           "sources", "changes", "uncertainties", "custom_required_field"]}}
    (output_dir / "case.json").write_text(json.dumps(case, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output_dir


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir")
    args = parser.parse_args()
    make_examples(args.output_dir)
