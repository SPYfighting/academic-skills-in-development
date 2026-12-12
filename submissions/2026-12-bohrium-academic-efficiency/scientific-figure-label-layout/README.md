# Scientific figure exact-label layout

A text-only Skill for correcting scientific figure labels from an authoritative per-label contract. It requires a real Harness image edit for official runs and compares the actual rendered labels afterward.

## What it does

- Binds each target label ID to input-given text and language.
- Supports English, Chinese, and explicitly bounded bilingual output without translating or adding languages.
- Preserves qualifiers, numbers, units, Greek letters, and superscript/subscript Unicode symbols.
- Estimates text fit, checks overflow and label/protected-region overlap, and still requires visual review.
- Preserves explicit target newlines separately from automatic soft wraps during mock rendering and SVG extraction.
- Compares actual SVG non-target text character by character, rejects omitted/changed/extra text, and keeps target labels out of the unexpected-text audit.
- Writes complete honest failed `result.json`/`qa.json` even when the modified image is missing or `--image` points outside the output directory.
- Preserves and reviews non-target text, graphics, colors, and relations.
- Produces the edited image, label audit, visual/provenance records, QA, and a dynamic case-compliant `result.json`.

## Quick start

1. Put the case at `/input/case.json` and its source under `/input`.
2. In every shell, set `SKILL_DIR=/skills/weekly-skill`; if `$SKILL_DIR/scripts/label_layout.py` is absent, set `SKILL_DIR=/app/submission`.
3. Run `prepare`, then read the generation request and call the actual Harness image edit tool.
4. Save and open the returned image. Create hash-bound `generation_runs.json`, `rendered_labels.json`, and `visual_review.json` from actual evidence.
5. Copy the manifest/layout and actual modification notes to `/app/output`, then run `validate` as shown in `SKILL.md`.
6. Supply any unknown mandatory result fields with `--field`; do not override authoritative results.

## Outputs

- Case-required edited image.
- `label_manifest.json`, `layout_plan.json`.
- `rendered_labels.json`, `label_audit.json`.
- `visual_review.json`, `generation_runs.json`, `modification_notes.md`.
- `qa.json`, `result.json`.

## Dependencies and limits

Scripts use only the Python 3 standard library. Raster post-render comparison is agent visual transcription, not OCR; it must be tied to the final image hash and actual inspection. SVG non-target text is read directly from the final DOM and compared exactly, while graphics still require visual review. Complex raster typography, font substitution, rich-text baseline placement, and generative non-target drift remain risks. Local SVG mock rendering is synthetic and always partial.

## Synthetic examples

- `examples/english_case/`: Chinese instruction, English-only output, qualifier and micro sign.
- `examples/bilingual_case/`: input-given English/Chinese pairs and protected qualifiers.
- `examples/symbol_case/`: Greek letters, micro sign, superscripts/subscripts, units, and temperature.

These examples contain no prepared result images and are not official cases or benchmark results. The final local regression run passed all 22 tests; this is implementation evidence, not an official score.
