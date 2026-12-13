# slide-template-layout-adapter

**Version:** v1.3.0  
**Tag:** `slide-template-layout-adapter-v1.3.0`  
**Challenge:** `ppt-710fbc72` / `ARMI:2611.000103v2`

A text-only Agent Skill for source-geometry-first migration of an existing academic PPTX into the target file's actual layout/master/theme inheritance system. The v1.3.0 scope is deliberately singular: preserve every source object's coordinates, dimensions, stacking order, and content while changing only safe page/theme associations. It does not reflow content, normalize direct font colors, generate narrative, or redraw charts.

## What it verifies

- every source slide has a real target `slide → layout → master → theme` chain and inherits the target layout/master background;
- the output retains the source slide canvas in EMUs, so a different target page size does not implicitly rescale source objects;
- every source object is copied in its original z-order; save/reopen checks require exact source `left/top/width/height` with **0 EMU tolerance**, including recursive group members;
- compatible source placeholders map one-to-one to actual target placeholder `idx/type`; their resolved source geometry is materialized as a local `xfrm`, while target text/theme inheritance remains available;
- an unconfirmed placeholder mapping becomes an editable local shape with an explicit `placeholder_mapping_unconfirmed` exception and `partial` template compliance; no free shape is mislabeled as a placeholder;
- direct text formatting is retained. Target fonts/colors therefore apply only where the source actually inherits rather than overrides them;
- source paragraphs, table text, numeric/unit tokens, image SHA-256 values, source locators, uncertainty text, and exact speaker notes are retained;
- pictures are not relocated, resized, or recropped by v4. The champion's save/reopen native-pixel/display aspect-ratio QA remains: at most 1% relative error and zero crop;
- PDF and every PNG preview come from an actual office renderer; failed rendering is never called success;
- `result.json` is materialized from the runtime `output_contract`, including unknown/nested fields;
- every adaptation-report limitation is propagated to result `limitations` and `uncertainties`; unresolved warnings/render/dynamic fields control `partial`, and failed core/geometry/aspect checks control `failed`;
- stale final/temporary PPTX files are removed before adaptation and after exception/core failure without deleting either input or parent versions.

## Install and invoke

The evaluator path is `/skills/weekly-skill`. The authoring fallback is `/app/submission`. Resolve them in each shell:

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/adapt_deck.py" ]; then SKILL_DIR=/app/submission; fi
python3 "$SKILL_DIR/scripts/preflight.py" --package "$SKILL_DIR" --smoke --report /app/work/preflight-smoke.json
```

Follow [SKILL.md](SKILL.md) for discover → map/review → adapt → render/inspect → dynamic result. Generated PPTX/PDF/PNG files are runtime artifacts and are not shipped in the submission.

## Dependencies

- Python 3.9+ and `python-pptx` for editable Open XML;
- Pillow and PyMuPDF for real PNG preview generation/checks;
- LibreOffice/`soffice` or an equivalent explicitly supplied renderer for PDF;
- no network, model API, private file, prepared answer, or automatic package installation is required by the scripts.

## Output and failure semantics

| State | Meaning |
|---|---|
| `success` | Core inheritance/content/exact-geometry/z-order/bounds/native-aspect checks and actual full-deck rendering passed, with no unresolved required field or adaptation warning. This does not certify source aesthetics or an official score. |
| `partial` | Editable core exists but rendering, an unconfirmed mapping, or required result fields remain unresolved. Read the explicit exceptions/limitations. |
| `failed` | Core artifact is missing/corrupt, full-deck coverage failed, inheritance/content/exact-geometry/z-order verification failed, or native/display aspect-ratio QA exceeds tolerance. |

Source overflow/overlap is not automatically repaired. Complex OLE/SmartArt/animation and some chart relationships retain the champion's explicit relationship-copy boundary. LibreOffice and PowerPoint can render fonts differently. Automated checks do not replace page-by-page visual inspection.

## Local validation (2026-12-13)

**6/6** focused synthetic tests passed. The six-page fixture contains editable text, a 3×3 table, one native PNG, direct Arial/red formatting, and distinct notes. It produced a real six-page PPTX/PDF and six nonblank 1080×810 PNGs with LibreOffice 26.2.4.2. All six adapted previews were opened and checked; the source was also rendered to compare the long-title page. Page 3's source title clipping remains visible by design; v4 does not conceal or repair it by reflow. Exact geometry/z-order, table values, numbers, notes, image hashes, target theme chains, and direct formatting passed. Unconfirmed-placeholder, geometry-mutation, and numeric-content-mutation regressions behaved as specified. No official three-case or score claim is made.

## Package files

- `scripts/geometry_first.py`: the sole v4 source-geometry-first adaptation path;
- `scripts/adapt_deck.py`: champion cleanup/entry wrapper and unchanged reusable QA helpers;
- other `scripts/`: discovery, mapping, rendering, dynamic result, and the sole preflight smoke;
- `references/layout-mapping.md`: mapping, placeholder confirmation, exception, and verification policy;
- `examples/`: synthetic six-slide source/table/figure/target generators, not prepared answers;
- `SUBMISSION.md`, `CHANGELOG.md`, `LICENSE`, `NOTICE.md`, `GITHUB_URL.txt`: review, history, license, provenance, and intended tag locator.

`GITHUB_URL.txt` points to the intended v1.3.0 tag. Local creation does not prove that a tag has been pushed or is anonymously accessible.
