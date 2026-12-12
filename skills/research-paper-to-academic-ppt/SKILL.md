---
name: evidence-first-paper-to-ppt
description: "Turn a research paper or supplied scientific material into an editable, template-native academic presentation with one claim per slide, page-level evidence mapping, speaker notes, and real rendered PDF/PNG previews. Use when the source PDF, audience/time/slide constraints, and template or starting deck must be preserved. Not for inventing scientific conclusions, redesigning figures, or submitting prepared answers."
---

# Evidence-first paper to academic PPT

Build a deck that can be presented and audited: every slide has one claim, every claim points back to the paper, and the editable file preserves the supplied template.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, the actual PDF/materials, template, and starting deck when supplied.
- Work in `/app/work`; final artifacts go to `/app/output`.
- Scripts use `python-pptx`, `pdfplumber`, PyMuPDF, Pillow, and LibreOffice when available. Missing tools are reported, not fabricated.
- Never submit or reuse prepared answers for the fixed cases.

## Non-negotiable gates

1. **Read the real source.** PDF parsing starts from the actual file; no pre-extracted answer layer is assumed.
2. **One claim per page.** Do not paste abstract/body paragraphs in order.
3. **Evidence before layout.** Each page binds claim, bullets, figure/table/section locator, numbers/units, notes, and template layout before building.
4. **Template-native editing.** Preserve master/layout/placeholders, footer, colors, and typography; edit a starting deck when required.
5. **Notes are separate.** Notes explain transition, emphasis, conditions, and backup evidence; they do not repeat slide text.
6. **Attempt real rendering.** Render the saved PPTX through LibreOffice or the environment office renderer and inspect the PDF/PNG when available. If the renderer is unavailable or conversion fails, preserve the editable PPTX, write the actual render report, continue to result assembly, and mark the case partial; never claim that rendering passed.
7. **Truthful limits.** Scanned/encrypted PDFs, missing figures, font gaps, placeholder shortages, and page-limit conflicts are explicit partial/failed states.

## Procedure

### 0. Resolve the installed Skill in every shell

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/build_result.py" ]; then
  SKILL_DIR=/app/submission
fi
test -f "$SKILL_DIR/scripts/build_result.py"
```

Do not rely on the current working directory or on a variable exported by an earlier shell.

### 1. Discover the case and index the paper

```bash
python3 "$SKILL_DIR/scripts/discover_case.py" \
  --case /input/case.json --input-dir /input --work-dir /app/work
```

Read `case_profile.json` and `evidence_index.json`. Confirm audience, duration, slide limit, template/starting deck, output contract, PDF page count, and pages with no text layer.

### 2. Write the evidence-first page contract

Create `/app/work/deck_plan.json` using `templates/deck_plan.template.json`. For every page provide:

- `page_id`, one `claim`, concise `title`, 3–5 `bullets`;
- `evidence_ids` pointing to exact paper records;
- `figure_ids`/`figure_path` only for real supplied or extracted figures;
- `notes` with transition/emphasis/conditions;
- `layout_index` for the supplied template;
- uncertainty when a source cannot be verified.

Each evidence record contains `id`, `source`, `page`, `locator`, `type`, and an exact `quote`. The quote must occur on the indexed page. Numbers on the slide must be supported by the cited quote.

### 3. Validate before building

```bash
python3 "$SKILL_DIR/scripts/deck_plan.py" \
  --plan /app/work/deck_plan.json \
  --evidence-index /app/work/evidence_index.json \
  --output /app/output/plan_validation.json
```

Do not build from a plan with errors. Fix the source mapping or mark the page partial; never invent a quote, figure, or number.

### 4. Build the editable deck

```bash
python3 "$SKILL_DIR/scripts/build_deck.py" \
  --plan /app/work/deck_plan.json \
  --evidence-index /app/work/evidence_index.json \
  --template <template.pptx> --starting-deck <starting.pptx> \
  --output-dir /app/output
```

Omit `--template`/`--starting-deck` only when the case allows a default deck. The script writes `presentation.pptx`, `evidence_map.json`, `evidence_map.md`, `changes.json`, and `deck_build_report.json`.

### 5. Render and inspect

```bash
python3 "$SKILL_DIR/scripts/render_deck.py" \
  --pptx /app/output/presentation.pptx --output-dir /app/output
```

Open every `slide-XX.png` and the rendered PDF. Check text overflow, clipping, figure/table legibility, font substitution, template/footer preservation, and slide count. A successful conversion does not certify scientific quality.

### 6. Build the case result

```bash
python3 "$SKILL_DIR/scripts/build_result.py" \
  --case /input/case.json --output-dir /app/output
```

Supply unknown mandatory fields with truthful `--field 'name={"value":...}'` overrides. Keep `status: partial` when evidence, rendering, or template constraints remain unresolved. `result.json` mirrors actual limitations into `uncertainties`. Missing core PPTX/evidence artifacts remain `failed`; a missing renderer alone does not erase an otherwise complete editable deliverable.

## Dependency-free preflight smoke

This synthetic smoke tests only truthful failure-result assembly with no third-party packages. It does not create or claim a PPTX, rendering, P01, or official-case result.

```bash
# preflight-smoke
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/build_result.py" ]; then
  SKILL_DIR=/app/submission
fi
mkdir -p /tmp/work_test/output
python3 "$SKILL_DIR/scripts/build_result.py" \
  --case /input/case.example.json --output-dir /tmp/work_test/output \
  --field 'custom_required_field={"value":"synthetic-smoke"}'
python3 -c 'import json; from pathlib import Path; p=Path("/tmp/work_test/output"); d=json.loads((p/"result.json").read_text(encoding="utf-8")); assert d["case_id"]=="synthetic-paper-to-ppt-001"; assert d["status"]=="failed"; assert d["uncertainties"]; assert not (p/"presentation.pptx").exists()'
```

## Failure handling

| Condition | Required action |
|---|---|
| PDF encrypted/scanned/no text | Record the exact limitation; use OCR only if actually available and verified. |
| Evidence quote not found | Fix the locator/quote or remove the unsupported claim; do not invent text. |
| Figure/table cannot be extracted | Keep the citation and mark the visual unavailable; do not substitute a decorative image. |
| Template placeholder missing | Record the fallback text box/layout and mark template compliance partial. |
| Slide limit exceeded | Reduce optional detail, never required evidence; record the conflict. |
| Font/render failure | Preserve the editable source, record the actual error, continue to `build_result.py`, and keep render/visual status unverified/failed with case status partial when core artifacts are complete. |
| Dynamic result field unknown | Provide a truthful override or mark partial with the missing field. |

## Package resources

- `scripts/discover_case.py`: file and PDF evidence indexing.
- `scripts/deck_plan.py`: evidence-first page-contract validation.
- `scripts/build_deck.py`: template-native PPTX, notes, evidence map, and change record.
- `scripts/render_deck.py`: LibreOffice PDF and PyMuPDF PNG rendering.
- `scripts/build_result.py`: dynamic result assembly.
- `scripts/package_qa.py`: text-package audit.
- `templates/deck_plan.template.json`: page/evidence contract template.
- `references/`: evidence, template, notes, and QA rules.
- `examples/`: synthetic source/template/plan generators and example plan only; no prepared formal outputs.
