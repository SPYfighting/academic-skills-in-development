---
name: evidence-guided-academic-slides
description: "Generate or locally edit editable academic slides with complete source-provided question/method/result/limitation coverage and page-level evidence cards. Use when numbers, units, figure/table labels, causal scope, notes, source locators, versions, honest limited sections, and real PDF/PNG rendering must remain aligned. Not for inventing absent sections, data, redrawn pseudo-figures, template redesign, or prepared answers."
---

# Evidence-guided academic slides

Focus: **every source-provided question/method/result/limitation section ↔ page ↔ original evidence**, including local edits that do not detach evidence. The v2 single variable is complete four-section accounting; v1 numeric/unit, figure/table, causal, source-byte, template, renderer, and local-edit behavior is retained. An absent or unselected source section must be explicit `limited`, never fabricated.

## Runtime contract

- Read the actual `/input/case.json`, `/input/task.md`, PDF/materials, template, and starting deck. Do not infer source content from labels.
- Work under `/app/work`; write actual deliverables under `/app/output`.
- Keep the editable PPTX, expanded evidence cards, notes, change/version records, real PDF/PNG previews when rendering succeeds, and a dynamic `result.json` containing `case_id` plus every original `output_contract` field.
- Core PPTX/evidence/version loss is `failed`; complete core artifacts with renderer or template limitations are `partial`. Never use a placeholder or generated curve as a paper figure.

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

2. **Author coverage and page cards.** Copy `templates/deck_plan.template.json` to `/app/work/deck_plan.json`. Declare all four `paper_coverage` keys. A `covered` section needs `page_ids` exactly matching every page with that `slide_role`, plus all and only their source `evidence_ids`. A `limited` section needs an honest `reason` and empty page/evidence lists; no page with that role may exist. Source review determines absence—the lexical gate does not prove absence. Every page has one claim, concise title/bullets, notes, `evidence_ids`, and source-bound `figure_ids`; every evidence record has an exact quote on the indexed PDF page. Set `figure_path` only to the actual manifest-bound source image for exactly one `figure_id`.

3. **Run the v2 coverage/evidence hard gate before building.**

   ```bash
   python3 "$SKILL_DIR/scripts/deck_plan.py" --plan /app/work/deck_plan.json --evidence-index /app/work/evidence_index.json --output /app/output/plan_validation.json
   ```

   The gate rejects missing/detached coverage declarations, limited sections with fabricated pages/evidence, unsupported numbers/units, page figure/table labels absent from the cited cards, unbound/mismatched figure paths, image-byte or manifest-hash changes, and causal wording not present in the cited evidence. Fix the coverage, claim, or evidence; do not bypass the gate.

4. **Build an editable deck.**

   ```bash
   python3 "$SKILL_DIR/scripts/build_deck.py" --plan /app/work/deck_plan.json --evidence-index /app/work/evidence_index.json --template <actual-template.pptx> --output-dir /app/output
   ```

   Use `--starting-deck` instead when the case requires adaptation. Omit both only if the case permits a default deck. Outputs include `presentation.pptx`, notes, `evidence_map.json/.md`, `changes.json`, and `versions.json`.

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
| Coverage declaration missing/detached | Reject; account for all four sections and bind covered pages to their exact evidence. |
| Source section absent/not delivered | Use `limited` with an honest reason and no fabricated page/card; result remains `partial`. |
| Quote/locator mismatch | Reject; locate the real text or remove/qualify the claim. |
| Wrong number/unit/figure label or causal expansion | Reject before build/edit; retain diagnostics. |
| Missing/bitmap-only figure | Cite the real figure; do not reconstruct values or insert a substitute placeholder. |
| Template placeholder missing | Use an editable fallback, record it, and mark `partial`. |
| Renderer unavailable/fails/times out | Preserve PPTX/evidence/versions and real error; delete stale previews and mark `partial`. |
| Core PPTX/evidence/version artifact missing | Mark `failed`; do not describe the run as a complete deck. |
| Non-target semantic object changes | Reject the local edit and keep the parent version. |
| Dynamic field unknown | Add a truthful value or retain null with an explicit limitation. |

## Package resources

- `scripts/discover_case.py`: actual-PDF page index.
- `scripts/deck_plan.py`: v2 four-section coverage and v1 evidence/claim hard gates.
- `scripts/build_deck.py`: editable PPTX, notes, coverage/evidence cards, and runtime version record.
- `scripts/edit_deck.py`: target-only text/notes editing with semantic non-target comparison.
- `scripts/render_deck.py`: real LibreOffice PDF and PyMuPDF PNG/pixel checks.
- `scripts/build_result.py`: dynamic contract and core/render status separation.
- `scripts/preflight.py`: the only package/preflight-smoke entry point.
- `examples/`: synthetic paper/template/plan fixtures, never formal answers.
