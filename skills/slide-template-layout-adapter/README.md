# slide-template-layout-adapter

**Version:** v1.2.0  
**Tag:** `slide-template-layout-adapter-v1.2.0`  
**Challenge:** `ppt-710fbc72` / `ARMI:2611.000103v2`

A text-only Agent Skill for migrating an existing academic PPTX into the target file's actual master/layout/placeholder inheritance system. The v1.2.0 scope retains v1's mapping-driven whole-deck adaptation and adds one variable: target-theme-driven font family/size/color normalization for safely identified text placeholders and plain text boxes, with scientific run semantics and explicit local exceptions preserved. It does not generate narratives or redraw charts.

## What it verifies

- every source slide has a real target `slide → layout → master` chain;
- title/body/subtitle/picture content follows target placeholder `idx/type`, verified after save/reopen;
- direct source `latin/ea/cs` typefaces, sizes, and solid text fills are cleared from safely identified text so real placeholders inherit through the target layout/master; plain text boxes do so only when master `otherStyle` and theme are structurally confirmed;
- bold, italic, underline, strike, capitalization, and superscript/subscript `baseline` survive a paragraph/run semantic signature comparison after save/reopen; symbol fonts, non-solid fills, unresolved links, and unconfirmed text-box inheritance are explicit local exceptions rather than guessed normalization;
- residual undisclosed direct font/color/size or lost local semantics is a core `failed` check;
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
| `success` | Core inheritance/content/theme-normalization/bounds/native-aspect checks and actual full-deck rendering passed, with no unresolved dynamic required field or recorded adaptation warning. Disclosed local theme exceptions and standing limitations remain visible; this is not absolute visual uniformity, scientific-quality certification, or an official-score claim. |
| `partial` | Editable core exists but rendering, missing slots, overflow, or required result fields remain unresolved. Read the specific limitations. |
| `failed` | Core artifact is missing/corrupt, full-deck coverage failed, inheritance/content verification failed, or native/display aspect-ratio QA exceeds tolerance. The source remains untouched in work. |

Complex OLE/SmartArt/animation and some chart relationships may not copy through `python-pptx`; failures are explicit. Theme checks inspect direct XML formatting and inheritance structure, not every renderer's effective font substitution. Symbol/non-solid-fill/link/unconfirmed-inheritance exceptions can remain and are listed in `adaptation_report.json`. Font and layout behavior can differ between LibreOffice and PowerPoint. Automated nonblank/geometry checks do not replace human visual inspection.

## Final local validation (2026-12-13)

**6/6** focused synthetic tests passed. The positive six-slide fixture cleared conflicting direct red Arial formatting while preserving bold/italic/underline, H2O subscript, E = mc2 superscript, and one disclosed Symbol-font exception. Save/reopen checks passed for all 13 safe text shapes, six real layout/master chains, exact paragraph/numeric/notes/image content, and native picture ratio. LibreOffice 26.2.4.2 produced a six-page PDF and six 1440×810 PNGs; all six previews were opened from cover through final slide. An unconfirmed master `otherStyle` case retained source formatting with an explicit exception; injected residual direct font and 25% picture distortion were rejected. `map_deck.py`, `render_deck.py`, and the ASTs of `clone_related_shape`, `contain`, and `picture_aspect_check` are unchanged from v1. Trace `work/traces/v3.jsonl` passed Playground CLI 0.1.61 validation with **52/52 usable events**. Shared preflight/package audit reports **0 errors and 18 UTF-8 files** in `work/preflight-v3.json`. Platform facts only: v1 attempt 158524 scored 71.6667 and v2 attempt 159332 scored 63.3333; v3 has no official score or claimed causal explanation.

## Package files

- `scripts/`: discovery, mapping, adaptation, rendering, dynamic result, and the sole preflight smoke.
- `references/layout-mapping.md`: mapping/override schema and fallback policy.
- `examples/`: generators for a synthetic six-slide source deck and real target template, plus an example case.
- `SUBMISSION.md`, `CHANGELOG.md`, `LICENSE`, `NOTICE.md`, `GITHUB_URL.txt`: review, version, license, provenance, and repository locator.

`GITHUB_URL.txt` is the intended stable tag location. Local creation/validation does not prove that the tag has been pushed or anonymously accessible.
