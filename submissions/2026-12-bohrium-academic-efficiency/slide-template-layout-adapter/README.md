# slide-template-layout-adapter

**Version:** v1.0.0  
**Tag:** `slide-template-layout-adapter-v1.0.0`  
**Challenge:** `ppt-710fbc72` / `ARMI:2611.000103v2`

A text-only Agent Skill for migrating an existing academic PPTX into the target file's actual master/layout/placeholder inheritance system. The v1 scope is deliberately singular: mapping-driven whole-deck adaptation, not narrative generation or chart redrawing.

## What it verifies

- every source slide has a real target `slide → layout → master` chain;
- title/body/subtitle/picture content follows target placeholder `idx/type`, verified after save/reopen;
- missing slots become editable local shapes with explicit reasons and `partial` status;
- placeholder and fallback pictures are contained from **native pixel width/height**, never from an already stretched shape; `add_picture` receives no forced width/height before fitting;
- save/reopen QA compares native-pixel and displayed aspect ratios with 1% relative tolerance and zero crop; any excess is a core `failed` check;
- source paragraphs, numeric/unit tokens, image hashes, source locators, uncertainty text, and exact speaker notes are retained;
- long text wraps and follows bounded, recorded size steps; unresolved overflow is not hidden;
- PDF and every PNG preview come from an actual office renderer; failed rendering is never called success;
- `result.json` is materialized from the runtime `output_contract`, including unknown/nested fields;
- every `adaptation_report.json` `limitations` entry is propagated to result `limitations` and `uncertainties`. Standing adaptation boundaries remain visible even on technical `success`; unresolved warnings/render/dynamic fields still control `partial`, and failed core/aspect checks control `failed`;
- each adaptation removes stale `presentation.pptx`, `presentation.tmp.pptx`, and `presentation.candidate.tmp.pptx` from the current output directory before mapping/adaptation, and removes them again on exception or core failure. Source/template and parent versions are not deleted; failed-result `outputs` cannot list a stale accepted deck.

## Install and invoke

The evaluator path is `/skills/weekly-skill`. The authoring fallback is `/app/submission`. Both contain the same relative files; resolve them in each shell:

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/adapt_deck.py" ]; then SKILL_DIR=/app/submission; fi
python3 "$SKILL_DIR/scripts/preflight.py" --package "$SKILL_DIR" --smoke --report /app/work/preflight-smoke.json
```

Follow [SKILL.md](SKILL.md) for the complete runtime sequence: discover → map/review → adapt → render/inspect → dynamic result. For a local synthetic example see [examples/README.md](examples/README.md). Generated PPTX/PDF/PNG files are runtime artifacts and are not shipped in the submission.

## Dependencies

- Python 3.9+ and `python-pptx` for editable Open XML;
- Pillow and PyMuPDF for real PNG preview generation/checks;
- LibreOffice/`soffice` or an equivalent explicitly supplied renderer for PDF;
- no network, model API, private file, prepared answer, or automatic package installation is required by the scripts.

`preflight.py --smoke` and failure-only dynamic result assembly use the standard library. Missing runtime dependencies must be reported rather than fabricated.

## Output and failure semantics

| State | Meaning |
|---|---|
| `success` | Core inheritance/content/bounds/native-aspect checks and actual full-deck rendering passed, with no unresolved dynamic required field or recorded adaptation warning. Propagated standing limitations remain disclosed; this is not a scientific-quality or official-score claim. |
| `partial` | Editable core exists but rendering, missing slots, overflow, or required result fields remain unresolved. Read the specific limitations. |
| `failed` | Core artifact is missing/corrupt, full-deck coverage failed, inheritance/content verification failed, or native/display aspect-ratio QA exceeds tolerance. The source remains untouched in work. |

Complex OLE/SmartArt/animation and some chart relationships may not copy through `python-pptx`; failures are explicit. Font and layout behavior can differ between LibreOffice and PowerPoint. Automated nonblank/geometry checks do not replace human visual inspection.

## Final local validation (2026-12-13)

**11/11** synthetic tests passed. Positive placeholder placement and missing-placeholder fallback both produced real six-page PPTX/PDF/PNG artifacts; all **12 previews** were opened for visual review. Native 1000×560 source-pixel ratios passed the 1% QA, and an intentional 25% width distortion was rejected. The wrong-idx/type regression preseeded stale final and candidate PPTX files: all were removed, the source bytes remained unchanged, and failed-result `outputs` excluded `presentation.pptx`. The regenerated trace has **138/138 usable events** (user 1 / assistant 80 / tool 57, all `reused:false`) and passed Playground CLI 0.1.61 validation. Final shared preflight/package audit: **0 errors, 18 UTF-8 files, 105858 bytes**. No official three-case or score claim is made.

## Package files

- `scripts/`: discovery, mapping, adaptation, rendering, dynamic result, and the sole preflight smoke.
- `references/layout-mapping.md`: mapping/override schema and fallback policy.
- `examples/`: generators for a synthetic six-slide source deck and real target template, plus an example case.
- `SUBMISSION.md`, `CHANGELOG.md`, `LICENSE`, `NOTICE.md`, `GITHUB_URL.txt`: review, version, license, provenance, and repository locator.

`GITHUB_URL.txt` is the intended stable tag location. Local creation/validation does not prove that the tag has been pushed or anonymously accessible.
