# Evidence-guided academic slides v1.1.0

Slug: `evidence-guided-academic-slides`  
Tag: `evidence-guided-academic-slides-v1.1.0`

A text-only Skill for generating and locally editing editable academic presentations with **complete source-provided question / method / result / limitation coverage** and page-level evidence cards. The v1 baseline was attempt `158519`, score **67.6667**, without a per-dimension summary; this package does not infer official deduction causes or predict a new score.

## Single v2 variable

The v1 evidence/claim gate is extended from result-focused cards to explicit four-section accounting. The renderer, template inheritance, source-image byte binding, and local-edit algorithm are retained. Every plan must declare:

- `covered`: exact `page_ids` for all pages with that `slide_role`, and all source `evidence_ids` used by those pages;
- `limited`: an honest source-scope `reason`, empty page/evidence lists, and no page with that role.

Thus an absent or undelivered section is visible rather than silently omitted or fabricated. The lexical gate verifies declarations and evidence links; it does **not** prove that a paper lacks a section, which requires source review.

## Inputs and outputs

Inputs are the actual case/task, research PDF/materials, audience/time/slide limits, and supplied template or starting deck. Runtime outputs include editable PPTX with notes, `evidence_map.json/.md` with `paper_coverage`, source index and figure manifest, changes and parent/child versions, real LibreOffice PDF and PyMuPDF PNG previews when available, visual/render reports, and dynamic `result.json`.

The package itself contains only UTF-8 text and synthetic generators. Binary PPT/PDF/PNG files are runtime artifacts, not submission resources.

## Quick start

```text
discover_case.py → author deck_plan.json with paper_coverage → deck_plan.py hard gate
→ build_deck.py → optional edit_deck.py → render_deck.py → build_result.py
```

Follow `SKILL.md`. Scripts resolve identically from `/skills/weekly-skill` and `/app/submission`; use actual paths rather than assuming a working directory.

## Evidence and coverage gates

Each evidence record contains `id`, `source`, PDF `page`, `locator`, `type`, and exact `quote`. The expanded page card carries claim/content hashes, section/coverage status, figure/asset binding, and uncertainty. Checks include:

- all four coverage declarations, exact section-page membership, and page/evidence attachment;
- no page or evidence card under a `limited` section;
- quote and PDF-page presence;
- numeric value/unit support, figure/table labels, and strong causal wording;
- exact `figure_id`/`path`/`sha256` equality between `figure_manifest.json` and `evidence_index.figure_assets`, plus fresh image SHA-256 recomputation;
- local-edit retention of previous evidence cards and unchanged non-target semantic objects.

This conservative lexical gate is not a scientific entailment solver or absence detector. Figure hashes prove source-byte identity, not general visual semantic recognition.

## Local editing and versions

`edit_deck.py` uses a new output directory and changes only target title/body/notes. It preserves previous evidence, coverage, figure/layout bindings, and non-target objects. The candidate PPTX is reopened before atomic promotion; failures remove accepted-looking final/candidate PPTX files in the edit directory while preserving the parent deck. Runtime `versions.json` version numbers are artifact lineage and are independent of the package tag v1.1.0.

## Dynamic output contract and status

Legacy field lists/maps and nested JSON Schema `properties`/`required` are supported. Missing required values force `partial`. `success` requires valid core evidence/deck/version artifacts, filled contract, matching real PDF/PNG, and no unresolved limitation. `limited` paper sections generate explicit warnings and therefore `partial`; missing core artifacts or evidence/edit-gate failure is `failed`.

## Dependencies

Python 3.9+, `python-pptx`, `pdfplumber`, PyMuPDF, Pillow, and LibreOffice/`soffice` for full runs; Matplotlib is used only by the synthetic paper generator. Missing dependencies/renderers are reported, never simulated. `preflight.py --smoke` checks the package and failed-result assembly, not full PPT creation.

## Focused local validation (2026-12-13)

**7/7** synthetic tests passed: four-section coverage, honest missing-limitation `partial`, invalid/detached coverage rejection, local-edit evidence/coverage preservation, detachment rejection, figure-byte tamper rejection, and shared preflight. Complete four-page and limited three-page PPTX/PDF/PNG were really rendered; complete 4/4 pages and edited result page were opened for visual review. Trace: **84/84 usable events** (`user` 1 / `assistant` 49 / `tool` 34, all `reused:false`), Playground CLI 0.1.61 valid. Final package audit: **0 errors, 23 UTF-8 files, 126421 bytes**. These are local fixtures, not official three-case results or a score extrapolation.

## Boundaries

No scientific conclusion invention, absent-section fabrication, bitmap digitization, automatic chart redraw, template/master redesign, or hidden-case answers. OCR, unusual units, cross-page tables, complex SmartArt/OLE/animation, font substitution, and PowerPoint-native rendering may require review. `GITHUB_URL.txt` is the planned tag URL; no Git, release, anonymous-access check, dry-run, or platform submission was performed.
