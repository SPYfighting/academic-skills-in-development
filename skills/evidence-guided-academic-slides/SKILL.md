---
name: evidence-guided-academic-slides
description: "Generate or locally edit editable academic slides with page-level evidence cards, a hard scientific-claim gate, and a non-blocking question/method/result/limitation coverage checklist. Keep numbers, units, figures, notes, source locators, versions, and real PDF/PNG rendering aligned; warn about uncovered or source-reviewed missing sections without rejecting the core PPTX. Not for inventing data, redrawn pseudo-figures, template redesign, or prepared answers."
---

# Evidence-guided academic slides

Focus: **claim ↔ original evidence alignment plus visible paper-section coverage**, including local edits that do not detach evidence. The complete v1 delivery and hard gate are retained; v1.2.0 adds only a non-blocking question/method/result/limitation checklist. Template handling, rendering, image-byte binding, and local editing are not new variables.

## Runtime contract

- Read the actual `/input/case.json`, `/input/task.md`, PDF/materials, template, and starting deck. Do not infer source content from labels.
- Work under `/app/work`; write actual deliverables under `/app/output`.
- Keep the editable PPTX, expanded evidence cards, `paper_coverage.json/.md`, notes, change/version records, real PDF/PNG previews when rendering succeeds, and a dynamic `result.json` containing `case_id` plus every original `output_contract` field.
- Core PPTX/evidence/version loss is `failed`; complete core artifacts with renderer, template, missing-section, or uncovered-section limitations are `partial`. Coverage warnings alone never cause `failed`. Never use a placeholder or generated curve as a paper figure.

## Resolve the installed Skill in every shell

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/preflight.py" ]; then
  SKILL_DIR=/app/submission
fi
test -f "$SKILL_DIR/scripts/preflight.py"
```

Both install paths use the same scripts. Do not rely on the caller's working directory.

## Procedure

1. **Index actual input and bind figure assets.** The command writes `figure_manifest.json` and embeds `figure_assets` in `evidence_index.json`, recording `figure_id`, input-relative path, and SHA-256 from actual image bytes. This is source-byte provenance, not visual semantic recognition.

   ```bash
   python3 "$SKILL_DIR/scripts/discover_case.py" --case /input/case.json --input-dir /input --work-dir /app/work
   ```

2. **Author page cards and review four paper sections.** Copy `templates/deck_plan.template.json` to `/app/work/deck_plan.json`. Every page has one claim, concise title/bullets, notes, `evidence_ids`, and source-bound `figure_ids`; every evidence record has an exact quote on the indexed PDF page. Set `figure_path` only to the actual manifest-bound source image for exactly one `figure_id`; never relabel an unrelated image or alter the recorded digest.

   In `paper_coverage`, review `question`, `method`, `result`, and `limitation`. For a present section, set `source_present:true` and list all relevant `source_evidence_ids`; attach them to slides whose `slide_role` matches that section. For a genuinely absent section, set `source_present:false`, leave source evidence/pages empty, record the reviewed PDF pages and a truthful reason, and do not invent a slide. Unknown presence stays unverified; lexical absence is not proof. `paper_coverage.json/.md` records source pages/evidence, slide pages, covered and uncovered evidence. `covered`, `limited`, and `partial` are visibility states, not hard-gate errors.

3. **Run the unchanged v1 hard gate plus non-blocking coverage reporting before building.**

   ```bash
   python3 "$SKILL_DIR/scripts/deck_plan.py" --plan /app/work/deck_plan.json --evidence-index /app/work/evidence_index.json --output /app/output/plan_validation.json
   ```

   The v1 gate rejects unsupported numbers/units, page figure/table labels absent from the cited cards, unbound/mismatched figure paths, image-byte or manifest-hash changes, and causal wording not present in the cited evidence. Fix the claim or evidence; do not bypass the gate. Coverage missing/mismatch/absence diagnostics go only to `warnings` and the coverage checklist: they do not enter `errors` or reject the PPTX.

4. **Build an editable deck.**

   ```bash
   python3 "$SKILL_DIR/scripts/build_deck.py" --plan /app/work/deck_plan.json --evidence-index /app/work/evidence_index.json --template <actual-template.pptx> --output-dir /app/output
   ```

   Use `--starting-deck` instead when the case requires adaptation. Omit both only if the case permits a default deck. Outputs include `presentation.pptx`, notes, `evidence_map.json/.md`, `paper_coverage.json/.md`, `changes.json`, and `versions.json`. A source-reviewed absent section is `limited`; a present but omitted/incomplete section is `partial` with `paper_section_uncovered`; both preserve the valid core deck.

5. **For a local text/notes edit,** copy the original plan, change only the target page's `title`, `claim`, `bullets`, `notes`, and optionally add evidence. Existing evidence IDs/cards, figure bindings, layouts, page order, and every non-target page must remain unchanged. Save the parent and edited versions in different output directories. The editor writes `presentation.candidate.tmp.pptx`, validates the reopened candidate, and only then promotes it; failed runs leave no accepted-looking final/candidate PPTX in the edit directory.

   ```bash
   python3 "$SKILL_DIR/scripts/edit_deck.py" --base-deck /app/output/presentation.pptx --base-plan /app/work/deck_plan.json --updated-plan /app/work/deck_plan.edited.json --evidence-index /app/work/evidence_index.json --target-page p3 --output-dir /app/output-edited
   ```

6. **Render the exact saved PPTX and inspect every page.**

   ```bash
   python3 "$SKILL_DIR/scripts/render_deck.py" --pptx /app/output/presentation.pptx --output-dir /app/output
   ```

   LibreOffice creates the PDF; PyMuPDF creates PNGs. The report records the actual command/version, page count, hashes, dimensions, nonwhite fraction, and content bounds. Conversion success is not scientific or human visual approval.

7. **Assemble the dynamic result.**

   ```bash
   python3 "$SKILL_DIR/scripts/build_result.py" --case /input/case.json --output-dir /app/output --field 'custom_required_field={"value":"case-specific truthful value"}'
   ```

   Read the actual contract: legacy field lists/maps and nested JSON Schema `properties`/`required` are supported. The shown custom key belongs only to the synthetic example. Supply other unknown mandatory fields with truthful `--field 'name=JSON'` values (dotted paths for nested fields); unresolved required fields remain null and force `partial`.

## Shared package/smoke gate

```bash
# preflight-smoke
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/preflight.py" ]; then SKILL_DIR=/app/submission; fi
python3 "$SKILL_DIR/scripts/preflight.py" --package "$SKILL_DIR" --output /app/work/preflight.json --smoke
```

This single smoke checks the UTF-8 text package, frontmatter/tag, dual-path-independent imports, and truthful `failed` result assembly in an empty temporary output. It does **not** claim PPT generation, rendering, an official case, or a score.

## Failure handling

| Condition | Required behavior |
|---|---|
| Quote/locator mismatch | Reject; locate the real text or remove/qualify the claim. |
| Wrong number/unit/figure label or causal expansion | Reject before build/edit; retain diagnostics. |
| Missing/bitmap-only figure | Cite the real figure; do not reconstruct values or insert a substitute placeholder. |
| Template placeholder missing | Use an editable fallback, record it, and mark `partial`. |
| Renderer unavailable/fails/times out | Preserve PPTX/evidence/versions and real error; delete stale previews and mark `partial`. |
| Core PPTX/evidence/version artifact missing | Mark `failed`; do not describe the run as a complete deck. |
| Non-target semantic object changes | Reject the local edit and keep the parent version. |
| Dynamic field unknown | Add a truthful value or retain null with an explicit limitation. |
| Source-reviewed paper section absent | Record `limited`, reviewed pages, and reason; preserve PPTX and mark final `partial`; never fabricate content. |
| Existing paper section not covered | Record `partial` and `paper_section_uncovered` with source/uncovered evidence; preserve PPTX and warn. |
| Coverage declaration missing/malformed/conflicting | Record a non-blocking warning/unverified state; never convert this alone into v1 `errors` or core `failed`. |

## Package resources

- `scripts/discover_case.py`: actual-PDF page index.
- `scripts/deck_plan.py`: unchanged v1 evidence-card/claim hard gate plus non-blocking coverage report.
- `scripts/paper_coverage.py`: four-section source/slide/evidence checklist and warnings; never a core gate.
- `scripts/build_deck.py`: editable PPTX, notes, expanded cards, and v1 version record.
- `scripts/edit_deck.py`: target-only text/notes editing with semantic non-target comparison.
- `scripts/render_deck.py`: real LibreOffice PDF and PyMuPDF PNG/pixel checks.
- `scripts/build_result.py`: dynamic contract and core/render status separation.
- `scripts/preflight.py`: the only package/preflight-smoke entry point.
- `examples/`: synthetic paper/template/plan fixtures, never formal answers.
