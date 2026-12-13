# Evidence-guided academic slides v1.2.0

Slug: `evidence-guided-academic-slides`  
Tag: `evidence-guided-academic-slides-v1.2.0`

A text-only Skill for generating and locally editing editable academic presentations while keeping scientific claims bound to exact source evidence. This version starts from the complete v1 delivery and adds one variable: **a non-blocking question/method/result/limitation coverage checklist with explicit warnings**. The v1 page evidence cards, claim gate, source-image byte binding, template handling, rendering, and local-edit algorithms are retained.

## Inputs and outputs

Inputs: actual case JSON/task text, research PDF/materials, audience/time/slide constraints, and the supplied template or starting deck. Runtime outputs include editable PPTX with notes, expanded page evidence cards, `paper_coverage.json/.md`, source index, changes and parent/child versions, real LibreOffice PDF and PyMuPDF PNG previews when available, visual/render reports, and dynamic `result.json`.

The package itself contains only UTF-8 text and synthetic example generators. Binary PPT/PDF/PNG files are runtime artifacts and are not submission resources.

## Quick start

Follow `SKILL.md`. The normal sequence is:

```text
discover_case.py → author deck_plan.json + paper_coverage source review
→ deck_plan.py v1 hard gate + non-blocking coverage report
→ build_deck.py → optional edit_deck.py → render_deck.py → build_result.py
```

Scripts resolve identically from `/skills/weekly-skill` (installed) and `/app/submission` (authoring fallback). Use actual input/output paths; never rely on a personal working directory.

## Evidence-card contract (unchanged v1 hard gate)

Each page references evidence records containing `id`, `source`, PDF `page`, `locator`, `type`, and exact `quote`. The expanded output card also carries claim/content hashes, figure/asset binding, and uncertainty. The hard gate checks:

- quote and PDF-page presence;
- numeric value/unit support, including percent versus percentage-point distinctions when expressed;
- figure/table labels in visible text and notes against that page's cited evidence;
- source-bound figure IDs and actual input images, never generated substitutes;
- exact `figure_id`/`path`/`sha256` list equality between the real sibling `figure_manifest.json` and `evidence_index.figure_assets`, plus fresh SHA-256 recomputation for every actual image before any manifest is copied;
- strong causal wording against causal language in the cited evidence;
- local-edit retention of all prior evidence cards and unchanged non-target semantic objects.

This conservative lexical gate is not a general scientific entailment solver. A pass does not prove scientific correctness; ambiguous claims require Agent/human review. The figure manifest proves source-byte identity and provenance, not general visual semantic recognition.

## Non-blocking paper section coverage

The optional `paper_coverage` plan object records an Agent's actual source review for `question`, `method`, `result`, and `limitation`:

```json
"paper_coverage": {
  "question": {"source_present": true, "source_evidence_ids": ["EV1"]},
  "method": {"source_present": true, "source_evidence_ids": ["EV2"]},
  "result": {"source_present": true, "source_evidence_ids": ["EV3", "EV4"]},
  "limitation": {
    "source_present": false,
    "source_evidence_ids": [],
    "reviewed_pages": [{"source": "paper.pdf", "page": 1}, {"source": "paper.pdf", "page": 2}],
    "reason": "The reviewed source contains no limitation statement; none was invented."
  }
}
```

Each output section records source presence and its basis, source pages, full source evidence cards, reviewed pages for declared absence, matching slide numbers/page IDs, attached evidence, and uncovered evidence IDs.

- `covered`: the source section is present and its declared source evidence is attached to corresponding section slides.
- `limited`: actual source review explicitly declares the section absent (`source_present:false`); no slide/evidence is invented. This produces a warning and final `partial`, while the valid PPTX remains.
- `partial`: the source exists but is uncovered/incompletely covered, declaration and slides conflict, or presence is unverified. `paper_section_uncovered` makes an existing-but-omitted section visible.

Coverage diagnostics never enter the v1 `errors` list and `blocking` is always `false`. Missing/malformed declarations also cannot delete or reject an otherwise valid PPTX. If no declaration is supplied, cited section slides provide a conservative presence/coverage fallback; otherwise the section remains unverified. Keyword absence is never treated as proof that a paper section is absent.

## Local editing and versions

`edit_deck.py` writes a new output directory, changes only target title/body/notes, preserves previous evidence and figure/layout bindings, and compares every non-target shape's text/type/geometry/image hash plus notes. It saves a candidate first and atomically promotes it only after evidence and non-target checks pass. Accepted edits regenerate the same coverage checklist alongside the retained page evidence cards and append `versions.json`; failed edits leave no accepted-looking final/candidate PPTX in the edit directory.

## Dynamic output contract and status

`contract.py` retains legacy `output_contract` forms and recursively traverses JSON Schema `properties`/`required`. A missing required value makes a core-valid run `partial`. `result.json` points to `paper_coverage.json` when available and lists both coverage files in `outputs`.

- `success`: core artifacts and dynamic contract validate, real PDF/PNG counts match, and no limitation/coverage warning remains.
- `partial`: core deliverables survive but rendering, template compliance, required fields, a source-reviewed missing section, or uncovered/unverified coverage remains limited.
- `failed`: editable/core evidence/version artifacts are absent or the unchanged v1 evidence/edit gate fails. Coverage warnings alone never cause `failed`.

## Dependencies

- Python 3.9+
- `python-pptx`, `pdfplumber`, `PyMuPDF` (`pymupdf`), and Pillow for full runs
- LibreOffice/`soffice` for real PPTX→PDF rendering
- Matplotlib only for generating the synthetic PDF/PNG example

Missing dependencies or renderers are reported, never simulated. `preflight.py --smoke` tests package integrity and failed-result assembly, not full PPT creation.

## Final local validation (2026-12-13)

**7/7** focused synthetic tests passed. Complete, genuinely missing-section, existing-but-uncovered, and locally edited cases produced real PPTX/PDF/PNG; malformed coverage remained non-blocking; evidence detachment, wrong numbers, and figure-byte tampering remained blocked by v1 gates. Opened result-page previews showed no visible text/figure overlap or clipping. Trace: **98/98 usable events** (`user` 1 / `assistant` 56 / `tool` 41, all `reused:false`), valid with Playground CLI 0.1.61. Shared preflight/package audit: **0 errors, 24 UTF-8 files**. These are local fixtures, not official three-case results or a platform score.

## Boundaries

No scientific conclusion invention, bitmap digitization, automatic chart redraw, template/master reconstruction algorithm, complex page-order optimization, hidden-case answers, or platform comparison is provided. Source absence requires honest Agent review; scanned/encrypted PDFs, OCR quality, complex SmartArt/OLE/animation, unusual units, font substitution, and ambiguous scientific language may require partial delivery and review.

`GITHUB_URL.txt` contains the planned public tag URL. Tag existence and anonymous accessibility require a later authorized release check; local creation of this package does not verify them.
