# Scientific figure exact-label layout

A text-only Skill for input-bound scientific figure label correction on the **locked original canvas**. v3 adds deterministic local-font text drawing for RGB/RGBA PNG inside explicit user target boxes. The v1 per-label contract and the v2 SVG implementation path are unchanged. No generative whole-image replacement is used.

## What it does

- Binds each target label ID to input-given text and language without translating, deleting qualifiers, or adding languages.
- Supports English, Chinese, explicitly bounded bilingual output, explicit newlines, units, Greek letters, and Unicode superscripts/subscripts when the selected font covers them.
- Replaces only local SVG target text objects while retaining the source canvas and every non-target DOM object.
- Renders PNG labels with a user-supplied readable local TTF/OTF/TTC file; binds the font SHA-256 and checks its Unicode `cmap` before drawing so missing glyphs fail instead of becoming silent boxes.
- Clips text and antialiasing to each declared target rectangle, preserves PNG dimensions and RGB/RGBA color mode, and independently requires zero changed pixels outside target rectangles.
- Refuses JPEG rendering and pixel-lock claims under ordinary lossy re-encoding. Other unsupported raster modes/formats also fail closed.
- Rejects whole-canvas wrappers/replacement, changed SVG dimensions/objects, changed PNG color mode, and final generative-image provenance.
- Writes `canvas_audit.json`, `label_audit.json`, `qa.json`, and complete honest failed `result.json` for failures.

## Quick start

1. Put the case at `/input/case.json` and its source under `/input`.
2. In every shell, set `SKILL_DIR=/skills/weekly-skill`; if `$SKILL_DIR/scripts/label_layout.py` is absent, set `SKILL_DIR=/app/submission`.
3. Run `prepare` and inspect the unchanged label manifest/layout.
4. For SVG, run `local-render --execution-mode official` exactly as in v2. For RGB/RGBA PNG, provide each label's local font explicitly:

   ```json
   {"family":"Noto Sans SC","path":"/path/to/NotoSansSC.ttf","size":26,"min_size":18}
   ```

   Then run the same `local-render --execution-mode official`. The output filename must retain `.png`; no font is downloaded or silently substituted.
5. Open the final image. For official raster delivery, replace the renderer's `deterministic-raster-command` records with observed `agent-visual-transcription`, and replace `unreviewed` visual status with the actual inspection result. Command-bound expected text is not OCR or visual evidence.
6. Copy manifest/layout/modification notes to `/app/output`, run `validate`, and supply any unknown mandatory result fields truthfully with `--field`.

See `SKILL.md` for exact commands, synthetic smoke, and failure behavior.

## Outputs

- Case-required edited image on the original canvas and in the original supported color mode.
- `label_manifest.json`, `layout_plan.json`.
- `rendered_labels.json`, `label_audit.json`, `canvas_audit.json`.
- `visual_review.json`, `generation_runs.json`, `modification_notes.md`.
- `qa.json`, dynamic case-compliant `result.json`.

## Dependencies and limits

SVG preparation/rendering/validation and PNG pixel audits use only the Python 3 standard library. Built-in PNG drawing additionally requires `Pillow==9.2.0` from `requirements-raster.txt` and an existing local font; both were present in the recorded v3 test environment. Font files are not bundled. Reusing identical input, layout, font bytes, and dependency produced byte-identical PNGs in the local repeat test; this is not a guarantee across other dependency/font versions.

Built-in PNG drawing supports nonrotated RGB/RGBA labels with solid target-box background fills. Nonzero rotation, arbitrary external masks, complex rich text, and other PNG modes are not implemented and return explicit failures. The initial fit uses the unchanged Unicode-width estimate; actual font glyph bounds are checked again before drawing. Any graphics inside an editable target box may be erased, so protected regions must exclude them and final visual review remains mandatory. No exhaustive font-quality or OCR claim is made.

JPEG is explicitly refused because normal JPEG re-encoding can alter pixels outside the edit box. A future lossless JPEG patch workflow would need its own decoded-pixel evidence; none is claimed here.

## Synthetic examples and evidence

- `examples/english_case/`, `examples/bilingual_case/`, and `examples/symbol_case/` remain SVG inputs and preserve the v2 path.
- The focused v3 run passed **13/13 tests**: v2/v3 SVG manifest/layout and rendered-byte parity; real RGB PNG English/scientific-symbol rendering; real RGBA PNG Chinese/English rendering; repeat-render byte identity; outside-target one-pixel and out-of-canvas rejection; RGBA→RGB rejection; JPEG refusal; missing Pillow/font/file/glyph failures; official unreviewed-raster rejection; and package audit.
- RGB: 800×450, **263,800** independently compared outside-target pixels, **0 changed**. RGBA: 800×480, **199,000** outside-target pixels, **0 changed**. The injected outside-target negative detected exactly **1** changed pixel at `(799,449)`.
- Both positive PNGs were actually opened and inspected after rendering. The selected Segoe UI Symbol font covered the tested superscripts/subscripts; Noto Sans SC intentionally failed the missing-glyph negative for `U+2076`, `U+207B`, and `U+2082`.

These are synthetic implementation tests, **not official cases, an official score, or proof of hidden-case improvement**. v2 attempt `159322` scored **97/100** and is the baseline; v3 was prepared locally without Git or platform submission and has no official score.
