# slide-template-layout-adapter v1.1.0

**Tag:** `slide-template-layout-adapter-v1.1.0`  
**Challenge:** `ppt-710fbc72` / `ARMI:2611.000103v2`

A text-only Agent Skill for migrating an academic PPTX into the target file's actual master/layout/placeholder inheritance system while retaining encountered non-placeholder chart XML and relationships. The v1 baseline was attempt `158524`, score **71.6667**, without a per-dimension summary; this package does not infer official deduction causes or predict a new score.

## Single v2 variable

The real `slide → layout → master` and placeholder `idx/type` mapping is unchanged. v2 adds explicit complex-object inventory and save/reopen verification, deliberately scoped to the real synthetic column chart used in validation:

- the output shape remains an editable chart, not a raster substitute;
- source/output chart XML SHA-256 values must match;
- every direct chart relationship must retain its `rId`, relationship type, external target, or internal target content type and byte SHA-256;
- the embedded workbook is therefore checked by bytes;
- copy or verification failure is explicit `partial`, with `complex_object_checks[].preserved=false`; no text/picture replacement is fabricated.

OLE, SmartArt, media, animation, signed/encrypted objects, external-link behavior, and unencountered chart variants are **not** claimed lossless. The implementation does not attempt a universal PowerPoint object framework.

## Retained whole-deck checks

- every source slide has a real target inheritance chain and verified placeholder `idx/type`;
- missing slots become editable local shapes with explicit reasons and `partial`;
- source paragraphs, numeric/unit tokens, image hashes, source locators, uncertainty text, and exact notes are retained;
- pictures use native pixel width/height, zero crop, and at most 1% native/display aspect-ratio relative error;
- unresolved text overflow is recorded rather than hidden;
- stale final/candidate PPTX files are removed on adaptation start/failure without touching source/template;
- PDF and every PNG preview come from an actual renderer;
- `result.json` follows the runtime `output_contract`, and complex-object failure cannot be overridden into success.

## Install and invoke

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/adapt_deck.py" ]; then SKILL_DIR=/app/submission; fi
python3 "$SKILL_DIR/scripts/preflight.py" --package "$SKILL_DIR" --smoke --report /app/work/preflight-smoke.json
```

Follow `SKILL.md`: discover → map/review → adapt → render/inspect → dynamic result. Generated PPTX/PDF/PNG files are runtime artifacts and are not shipped in this text-only package.

## Dependencies

Python 3.9+ and `python-pptx`; Pillow and PyMuPDF for PNG checks; LibreOffice/`soffice` or an explicitly supplied renderer for PDF. No network/model API or automatic installation is required. Missing dependencies are reported rather than fabricated.

## Output states

| State | Meaning |
|---|---|
| `success` | Core inheritance/content/bounds/native-aspect checks and actual full-deck rendering passed, all encountered charts verified, and no unresolved warning/dynamic field remains. Standing scope limitations stay disclosed. |
| `partial` | Editable core exists but chart preservation, rendering, slots, overflow, or required fields are unresolved. Read `complex_object_checks` and `limitations`. |
| `failed` | Core artifact/inheritance/content/native-aspect checks fail or the full deck cannot be delivered. The source remains untouched. |

## Focused local validation (2026-12-13)

**5/5** synthetic tests passed. The positive fixture produced six real PPTX/PDF/PNG pages with an editable chart whose XML and embedded-workbook relationship bytes matched. An injected chart relationship-copy failure retained the other six pages and produced real six-page rendering plus `partial`, without a chart substitute. Native-ratio distortion and wrong idx/type + stale-deck regressions remained failed/cleaned. Positive 6/6 previews and the negative chart page were opened; the final chart placement has no visible text overlap. Trace: **52/52 usable events** (`user` 1 / `assistant` 31 / `tool` 20, all `reused:false`), Playground CLI 0.1.61 valid. Final package audit: **0 errors, 18 UTF-8 files, 114590 bytes**. No official three-case or score claim is made.

## Package files and boundaries

`scripts/` contains discovery, mapping, adaptation, rendering, dynamic result, and the sole preflight. `references/layout-mapping.md` documents mapping/overrides; `examples/` generates a six-slide source with a real chart and target template. Font/layout behavior can differ between LibreOffice and PowerPoint; automated checks do not replace scientific or human visual review. `GITHUB_URL.txt` is the planned tag URL; no Git, release, anonymous-access check, dry-run, or platform submission was performed.
