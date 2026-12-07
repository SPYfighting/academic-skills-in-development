# Sources and licenses

This skill is a new, self-contained implementation for the Bohrium Playground scientific-diagram workorder. It adapts workflow concepts, not the Adobe Illustrator/VTracer runtime, from the author's public MIT-licensed repository:

- `scientific-illustrator-local` v0.2.1, in [SPYfighting/my-academic-skills](https://github.com/SPYfighting/my-academic-skills), commit `a7bf565cc826054b27f3822257366eec15449be6`. Adapted concepts: editable SVG with live text, source-preserving edits, explicit QA gates, and separation of labels from artwork.
- `paper-anchor` v0.4.2, same repository and commit. Adapted concept: stable evidence IDs and explicit source/uncertainty records.

The implementation in `scripts/` is new pure-Python code and does not include Adobe Illustrator, VTracer, proprietary models, fonts, or third-party binaries. Python renderers are optional and retain their own licenses:

- cairosvg / cairocffi (LGPL/MPL options), Pillow (HPND), rsvg-convert (LGPL), Chromium (BSD-style), Inkscape (GPL), LibreOffice (MPL/LGPL), svglib/reportlab (BSD).

Preserve the MIT license in the repository root when redistributing this skill.
