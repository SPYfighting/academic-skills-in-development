# Evidence-guided academic slides v1.3.0

Slug: `evidence-guided-academic-slides`  
Tag: `evidence-guided-academic-slides-v1.3.0`

A text-only Skill for generating and locally editing editable academic presentations while keeping result-page scientific claims bound to exact source evidence. This version branches directly from the v1 champion and retains its evidence-card/claim gate. The sole v1.3.0 variable is **evidence-density-aware page visual organization**: a core-conclusion band, complete key-value/bullet area, and contained real source figure. It neither rewrites evidence nor redraws charts.

## Inputs and outputs

Inputs: actual case JSON/task text, research PDF/materials, audience/time/slide constraints, and the supplied template or starting deck. Outputs at runtime: editable PPTX with notes, expanded page evidence cards, source index, changes and parent/child versions, real LibreOffice PDF and PyMuPDF PNG previews when available, visual/render reports, and dynamic `result.json`.

The package itself contains only UTF-8 text and synthetic example generators. Binary PPT/PDF/PNG files are runtime artifacts and are not submission resources.

## Quick start

Follow `SKILL.md`. The normal sequence is:

```text
discover_case.py → author deck_plan.json → deck_plan.py hard gate
→ build_deck.py → optional edit_deck.py → render_deck.py → build_result.py
```

Scripts resolve identically from `/skills/weekly-skill` (installed) and `/app/submission` (authoring fallback). Use the actual input and output paths; never run from a personal working-directory assumption.

## Evidence-card contract

Each page references one or more evidence records containing `id`, `source`, PDF `page`, `locator`, `type`, and exact `quote`. The expanded output card also carries claim/content hashes, figure/asset binding, and uncertainty. The hard gate checks:

- quote and PDF-page presence;
- numeric value/unit support, including percent versus percentage-point distinctions when expressed;
- figure/table labels in visible text and notes against that page's cited evidence;
- source-bound figure IDs and actual input images, never generated substitutes;
- exact `figure_id`/`path`/`sha256` list equality between the real sibling `figure_manifest.json` and `evidence_index.figure_assets`, plus fresh SHA-256 recomputation for every actual image before any manifest is copied;
- strong causal wording against causal language in the cited evidence;
- local-edit retention of all prior evidence cards and unchanged non-target semantic objects.

This conservative lexical gate is not a general scientific entailment solver. A pass does not prove scientific correctness; ambiguous claims require Agent/human review.

The figure manifest proves source-byte identity and provenance, not general visual semantic recognition. A different requested path, replaced image bytes, an evidence-index-only digest edit, or an independent path/hash edit to the real `figure_manifest.json` is rejected. A failed build copies neither the inconsistent manifest nor an accepted-looking PPTX. An attacker who replaces both the asset and both manifest records still requires separate source/provenance review.

## Density-aware visual organization

`build_deck.py` measures claim/bullet length and count, then places the unchanged claim in an editable conclusion band, retains every bullet in the key-value region, and contains the real source figure without crop or distortion. Short figure pages allocate 45% of content width to the figure; denser pages rebalance toward text. Font sizes are selected conservatively without deleting or rewriting content. Full evidence quotes stay in `evidence_map.json/.md`, not in stacked on-slide quotation cards. Per-page density, selected font sizes, and figure bounds are recorded in `deck_build_report.json`.

## Local editing and versions

`edit_deck.py` writes a new output directory, changes only target title/claim/body/notes, synchronizes the target conclusion band and its density-aware sizing, preserves previous evidence and figure/layout bindings, and compares every non-target shape's text/type/geometry/image hash plus notes. It saves `presentation.candidate.tmp.pptx` first and atomically promotes it to `presentation.pptx` only after evidence and non-target checks pass. Failure removes accepted-looking final/candidate PPTX files in the edit output directory while preserving the parent deck. Accepted edits append `versions.json`; page reordering, evidence removal/card mutation, asset/layout changes, and non-target changes are rejected.

## Dynamic output contract

`contract.py` retains the original list/field-map `output_contract` forms and also recursively traverses JSON Schema `properties`/`required` objects. Nested required fields use dotted paths. A missing required value makes a core-valid run `partial`, never `success`; the full real-artifact probe covers `partial → success → failed` without modifying the input contract.

## Dependencies

- Python 3.9+
- `python-pptx`, `pdfplumber`, `PyMuPDF` (`pymupdf`), and Pillow for full runs
- LibreOffice/`soffice` for real PPTX→PDF rendering
- Matplotlib only for generating the synthetic PDF/PNG example

Missing dependencies or renderers are reported; they are never simulated. `preflight.py --smoke` uses only the standard library but tests failed-result assembly, not full PPT creation.

## Status semantics

- `success`: core evidence/deck/version artifacts exist and validate, the dynamic contract is filled, real PDF/PNG counts match, and automated checks report no limitation.
- `partial`: core deliverables survive but rendering, template compliance, visual checks, or required result fields remain limited.
- `failed`: editable/core evidence/version artifacts are absent or the evidence/edit gate fails.

## Final local validation (2026-12-13)

**6/6** focused synthetic tests passed for complete, text-dense, figure-rich, local-edit, negative-gate, and shared-preflight cases. All four delivery cases produced real 4-page PPTX/PDF and four 1440×810 PNGs; all 16 final page images were opened and inspected. The v1/v4 expanded evidence pages were compared equal, embedded image hashes matched the manifest, and local-edit non-target semantic SHA-256 stayed unchanged. The current trace contains **82/82 usable events** and passed Playground CLI 0.1.61 validation. Shared preflight/package audit: **0 errors, 23 UTF-8 files**. These are local fixture results, not official three-case results or a platform score.

## Boundaries

No scientific conclusion invention, bitmap digitization, automatic chart redraw, template/master reconstruction algorithm, complex page-order optimization, hidden-case answers, or platform comparison is provided. Scanned/encrypted PDFs, OCR quality, complex SmartArt/OLE/animation, unusual units, font substitution, and ambiguous causal language may require partial delivery and review.

`GITHUB_URL.txt` contains the planned public tag URL. Tag existence and anonymous accessibility require a later authorized release check; local creation of this package does not verify them.
