# Evidence-first paper to academic PPT v1.1.0

A text-only Skill for turning a research paper into an editable, template-native academic presentation with page-level evidence mapping, speaker notes, and real rendered previews.

## Quick start

1. `scripts/discover_case.py` indexes the actual PDF and case files.
2. The Agent writes `deck_plan.json` from `templates/deck_plan.template.json`, binding each page claim to exact evidence.
3. `scripts/deck_plan.py` validates quotes, page locators, numbers, notes, and slide limits.
4. `scripts/build_deck.py` builds or edits the PPTX and writes evidence/change records.
5. `scripts/render_deck.py` attempts LibreOffice rendering and writes PDF/PNG previews when available; otherwise it records the real limitation and preserves the editable PPTX.
6. `scripts/build_result.py` assembles the dynamic `result.json`.

## Outputs

- Editable `presentation.pptx`.
- `evidence_map.json` and `evidence_map.md`.
- `changes.json`, `deck_build_report.json`, `render_report.json`.
- Rendered `presentation.pdf` and per-slide PNG previews when rendering is available and verified.
- `result.json` with case id, status, sources, limitations, uncertainties, and contract fields. Core PPTX/evidence loss is `failed`; complete core artifacts with unavailable/failed rendering or placeholder fallback are `partial`.

## Dependencies

python-pptx, pdfplumber, PyMuPDF, Pillow, and LibreOffice are used when available. Missing PDF text, figures, fonts, placeholders, or renderers are reported honestly.

## Boundaries

- Does not invent scientific conclusions or data.
- Does not paste paper paragraphs sequentially.
- Does not replace a supplied template with a generic deck when template compliance is required.
- Does not include prepared formal outputs in the Skill package.
