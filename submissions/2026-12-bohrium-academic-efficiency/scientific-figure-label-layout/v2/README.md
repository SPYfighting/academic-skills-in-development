# Scientific figure exact-label layout

A text-only Skill for input-bound scientific figure label correction on the **locked original canvas**. v2 replaces v1's generative whole-image editing strategy with deterministic local text/vector rendering and independent non-target audits. The v1 per-label contract is unchanged.

## What it does

- Binds each target label ID to input-given text and language without translating, deleting qualifiers, or adding languages.
- Supports English, Chinese, and explicitly bounded bilingual output, explicit newlines, units, Greek letters, and Unicode superscripts/subscripts.
- Estimates fit and checks overflow, label/protected-region overlap, and final visual layout.
- Replaces only local SVG target text objects while retaining the source canvas and every non-target DOM object.
- Rejects whole-canvas wrappers/replacement, changed SVG dimensions/objects, and final generative-image provenance.
- Decodes supported PNG files and requires zero changed pixels outside declared target regions; actual raster text drawing still needs a deterministic editor in the runtime.
- Compares actual SVG target and non-target text character by character and uses final-hash-bound visual transcription for raster labels.
- Writes `canvas_audit.json`, `label_audit.json`, `qa.json`, and complete honest failed `result.json` even for missing/external images.

## Quick start

1. Put the case at `/input/case.json` and its source under `/input`.
2. In every shell, set `SKILL_DIR=/skills/weekly-skill`; if `$SKILL_DIR/scripts/label_layout.py` is absent, set `SKILL_DIR=/app/submission`.
3. Run `prepare` and inspect the unchanged label manifest/layout.
4. For SVG, run `local-render --execution-mode official`. For PNG, use an actually available deterministic local text editor and record final source/output hashes; never substitute a generated whole image.
5. Open the final image, replace the official renderer's `unreviewed` visual record with observed agent review, and create actual DOM/visual label records.
6. Copy manifest/layout/modification notes to `/app/output`, run `validate`, and supply any unknown mandatory result fields truthfully with `--field`.

See `SKILL.md` for exact commands, synthetic smoke, local background-repair limits, and failure behavior.

## Outputs

- Case-required edited image on the original canvas.
- `label_manifest.json`, `layout_plan.json`.
- `rendered_labels.json`, `label_audit.json`, `canvas_audit.json`.
- `visual_review.json`, `generation_runs.json`, `modification_notes.md`.
- `qa.json`, dynamic case-compliant `result.json`.

## Dependencies and limits

Scripts use only the Python 3 standard library. Built-in local rendering is SVG→SVG. The PNG audit supports non-interlaced 8-bit color types 0/2/3/4/6, but this package does not claim built-in PNG text drawing; a deterministic runtime editor is required. Unsupported raster formats fail closed. Target regions are the only pixels allowed to change in PNG; protected regions and visual review must still protect any graphics crossing those boxes.

SVG comparison proves preservation of non-target DOM objects and attributes, not font appearance. Raster label comparison is agent visual transcription, not OCR. Complex typography, glyph coverage, rich-text baselines, and small-text visual reading remain risks. Generative assistance, when unavoidable, is restricted to a local target-background patch followed by deterministic compositing and the same final audits.

## Synthetic examples and evidence

- `examples/english_case/`: Chinese instruction, English-only output, qualifier and micro sign.
- `examples/bilingual_case/`: input-given English/Chinese pairs and protected qualifiers.
- `examples/symbol_case/`: Greek letters, micro sign, superscripts/subscripts, units, and temperature.

The focused local regression run passed all **15 tests**, including unchanged v1/v2 manifests/layouts, actual source SVG canvas/non-target comparison, whole-redraw and dimension-change rejection, target/bilingual/symbol regressions, decoded PNG positive/negative pixel audits, and complete exception results. These are synthetic implementation tests, **not official cases, an official score, or proof of hidden-case improvement**. v1 attempt `158510` scored 96 with no per-dimension summary; this package does not attribute that score's deductions to the observed v1 generative drift.
