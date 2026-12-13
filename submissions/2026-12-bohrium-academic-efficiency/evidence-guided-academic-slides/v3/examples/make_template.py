from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt


def make_template(output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    for layout in prs.slide_layouts:
        for shape in layout.shapes:
            if getattr(shape, "is_placeholder", False) and shape.placeholder_format.type in {1, 3}:
                for paragraph in shape.text_frame.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = "DejaVu Sans"
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bar = slide.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.18))
    bar.fill.solid()
    bar.fill.fore_color.rgb = RGBColor(68, 119, 170)
    bar.line.fill.background()
    footer = slide.shapes.add_textbox(Inches(0.5), Inches(7.05), Inches(12.3), Inches(0.3))
    footer.text = "Synthetic laboratory template — preserve footer"
    footer.text_frame.paragraphs[0].runs[0].font.size = Pt(10)
    prs.save(str(output_path))
    return output_path


if __name__ == "__main__":
    import sys
    make_template(sys.argv[1])
