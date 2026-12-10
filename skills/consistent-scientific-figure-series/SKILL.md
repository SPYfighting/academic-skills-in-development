---
name: consistent-scientific-figure-series
description: "Reuse supplied assets and explicit style tokens to restyle, replace, or extend a scientific figure series while preserving scientific meaning, exact labels, layout orientation, node counts, and edge direction. Use when a Harness Agent must actually call the environment image-generation/edit model and deliver editable SVG, PNG previews, reusable asset-object-figure mappings, style configuration, generation provenance, QA, and a case-compliant result.json. Not for inventing scientific content or returning prompt advice without generated artifacts."
---

# Consistent scientific figure series

Produce actual files, not recommendations. The model call, content-protection map, editable SVG, exported PNG, reusable configurations, and `result.json` are separate deliverables; none substitutes for another. For an existing editable SVG, preserve that source's semantic structure and geometry and change only its presentation styles; an image-model draft is a visual reference, never a redraw authority.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, all supplied figures/assets, and `environment/resources.yaml` when present. The case-specific `task.md` and `output_contract` override the canonical names below.
- Work in `/app/work`; write final artifacts under `/app/output`.
- Canonical outputs: one `.svg` and `.png` per figure, `asset_map.json`, `style.json`, `generation_runs.json`, `qa.json`, and `result.json`. Copy/rename to every exact path required by `output_contract`.
- Scripts use only Python 3 standard library. `SKILL_DIR` below means the mounted skill directory, normally `/skills/weekly-skill`.
- Never use `--allow-synthetic` in a real Harness run. It exists only for the checked-in hand-written test fixture.

## Non-negotiable gates

1. **Actually invoke the image model.** Resolve the environment's image generation/edit tool and call it for every restyled, replaced, or added figure. A prompt, SVG alone, or deterministic script is not a model call. For an available `generate_image`-compatible tool, pass the concrete prompt, every required asset/reference in `reference_images`, and a real `/app/work/model/...png` destination. Otherwise call the equivalent tool named by the Harness. Record what was actually returned; never invent a model name, request id, or successful result.
2. **Use the model result as visual reference.** Inspect every returned draft and use it when confirming visual tokens and comparing the final rendering. Keep drafts in `/app/work/model/`; do not leave an unused model call as decorative compliance. For an existing editable SVG, never import the draft's text, object identities, layout, node/edge geometry, or XML IDs into the final SVG.
3. **Protect content before styling.** Freeze scientific statements, exact labels/numbers/units, layout orientation, node count/identity, edges and direction, and required asset/object counts in `asset_map.json`. Style may change; these facts may not unless the case explicitly replaces them. For restyle, the existing source SVG is authoritative; for replace, the replacement source is authoritative; for add, the case-supplied new content is authoritative.
4. **Reuse identity.** An asset maps to a scientific object, and that object maps into every relevant figure. The same object keeps `asset_ids`, `style_token`, and `render_token` across the series. Do not substitute a visually similar but unapproved asset.
5. **Editable, source-preserving delivery.** Final SVG has real vector shapes and live `<text>`/`<tspan>`, not a raster wrapper, outlined labels, scripts, or `foreignObject`. When the authoritative source is an annotated editable SVG, retain every element, text value, node/edge, XML ID, geometric attribute, and non-style attribute byte-for-byte at the XML-value level; change only allowlisted presentation style properties. Final PNG is rendered from that final SVG so the two representations agree.
6. **Add/replace inherits.** `replace` retains the replaced figure's protection baseline except changes explicitly supplied by the case. `add` derives its protection baseline only from the case. Both set `inherits_from` to an existing figure and reuse the same style `version`, object mappings, and tokens; do not start a second style.
7. **Truthful status.** Model/tool/export failures and unresolved semantic uncertainty produce `partial` or `failed` plus limitations. Never claim visual or scientific verification that was not performed.

## Procedure

### 1. Discover the real case and contract

```bash
python3 "$SKILL_DIR/scripts/discover_case.py" --input /input --work /app/work
```

Read `/app/work/case_profile.json`, the complete `/input/task.md`, and source files. Inspect raster references visually; inspect SVG labels and structure. Enumerate figures, required object instances, allowed assets, reference styles, operations, and exact output paths. If discovery and your reading disagree, resolve the disagreement before generating.

### 2. Freeze the asset map, protection checklist, and style

Write `/app/work/asset_map.json` and `/app/work/style.json` from `schemas/asset-map.schema.json` and `schemas/style.schema.json`. Include every protected node label in `protected_text`; record scientific meaning and statements in prose for the agent's visual review. Set `node_count` explicitly. Record edge `source`, `target`, `kind`, and `directed` even when an edge has no visible text.

Derive tokens from the supplied reference rather than a generic “top-journal” look. Palette values are hex colors; object rules name geometry, icon, fill/stroke/text palette tokens, and line style. Typography and strokes are explicit. Read `references/content-and-style-rules.md`.

Validate before spending model calls:

```bash
python3 "$SKILL_DIR/scripts/validate_config.py" \
  --mapping /app/work/asset_map.json --style /app/work/style.json \
  --input /input --report /app/work/config_validation.json
```

### 3. Call the image model once per changed figure

Read `references/model-call.md` and invoke the environment tool now. Give each call:

- the operation (`restyle`, `replace`, or `add`) and figure id;
- required object assets and style references as actual image inputs, not only their names;
- the full protection checklist, exact text, orientation, node count, and edge list;
- the same style tokens and confirmed render tokens used by the rest of the series;
- an instruction to make a clean visual draft without adding scientific content.

For existing SVGs, preserve the original as the semantic authority even when the model draft is attractive. For replacements, use the replacement source's content and the inherited style. For additions, reuse existing object assets and styles; introduce a new object only when the case supplies it.

Write `/app/work/generation_runs.json` immediately after the calls. Minimum record per figure:

```json
{"figure_id":"fig-a","status":"completed","tool":"actual-tool-name","model":"actual-reported-model-or-unknown","synthetic":false,"draft":"/app/work/model/fig-a.png","artifacts":["figures/fig-a.svg","figures/fig-a.png"],"notes":"actual return/fallback information"}
```

Use `status: "failed"` and the actual error when a call fails. Do not mark completed until a draft was returned and inspected. If the tool reports no model name, use `"unknown"` rather than guessing.

### 4. Build editable final figures without redraw drift

Follow `references/svg-contract.md`; never embed the model draft as `<image>`.

**Authoritative annotated editable SVG (restyle, replacement SVG, or case-supplied addition SVG):** use the mapped `source` file itself, not the model draft, as the semantic and geometric starting point. Run the source-preserving editor:

```bash
python3 "$SKILL_DIR/scripts/source_svg_style.py" \
  --source '/input/<figure-source.svg>' \
  --output '/app/output/figures/<figure-id>.svg' \
  --mapping /app/work/asset_map.json --style /app/work/style.json \
  --figure-id '<figure-id>' \
  --report '/app/work/source-preservation/<figure-id>.json'
```

The editor copies the XML tree, applies the confirmed palette/typography/strokes to existing elements, and audits that text, node/edge inventories, XML IDs, geometry, and all non-style attributes are unchanged. Only the presentation properties listed in `references/svg-contract.md` may differ. Do not manually redraw, move, relabel, regroup, add, or delete anything. The model draft only informs visual comparison and token selection. For `replace`, `--source` is the **replacement** SVG, not the obsolete figure. For `add`, use an editable source only when the case actually supplies one.

**No editable SVG source:** retain v1 behavior. Reconstruct editable shapes and live text from the inspected model draft plus the applicable authority: replacement source plus explicit case changes for `replace`, or case-supplied content for `add`. Do not invent source geometry for an addition. Retain stable node/edge IDs and the required `data-*` semantics; keep decorative marks outside semantic node groups.

The strict editor requires the source to carry the semantic annotations and layers already required by the final SVG contract. If an existing SVG lacks them, do not silently redraw it or add semantic IDs under the style-only claim. Keep the source, record the incompatibility, and leave the run `partial` unless the case supplies a compliant annotated editable source.

Export each final SVG to its mapped PNG using an available renderer (for example CairoSVG, `rsvg-convert`, Inkscape, or the environment renderer). Record renderer fallbacks in generation notes/limitations. Do not submit a PNG that came from a different draft than the final SVG.

Copy the reviewed mapping/style/runs to canonical output names:

```bash
cp /app/work/asset_map.json /app/output/asset_map.json
cp /app/work/style.json /app/output/style.json
cp /app/work/generation_runs.json /app/output/generation_runs.json
```

### 5. Assemble the real result and run QA

```bash
python3 "$SKILL_DIR/scripts/build_result.py" \
  --case /input/case.json --mapping /app/output/asset_map.json \
  --runs /app/output/generation_runs.json --result /app/output/result.json \
  --status partial

python3 "$SKILL_DIR/scripts/qa.py" \
  --case /input/case.json --mapping /app/output/asset_map.json \
  --style /app/output/style.json --runs /app/output/generation_runs.json \
  --result /app/output/result.json --output /app/output --report /app/output/qa.json
```

If `output_contract` has a mandatory field not recognized by the builder, supply its truthful value using `--field 'field_name={"actual":"value"}'`; never leave a mandatory field null. Exact artifact paths in the contract are authoritative.

### 6. Inspect, repair, and finalize

Open every final PNG and compare it with its source, replacement instruction, model draft, and `scientific_statements`. Check all labels/numbers/units, object/asset identity and counts, orientation, edge endpoints/directions, typography, palette, icon geometry, clipping, and overlap. Automated QA does **not** prove scientific meaning or visual fidelity.

Repair presentation style/configuration and export again, then rerun QA. For every source-edited figure, rerun the same editor command with `--check` against the final SVG; any text/node/edge/ID/geometry/non-style difference must be fixed before success. A semantic change requested by the case belongs in a replacement/addition authority, not in a restyle source; an unrequested semantic change is a failure, not an improvement. After every real model run and visual review passes, set in `result.json`:

```json
"visual_review": {"status":"passed","reviewer":"harness-agent","figures":["...actual ids..."]}
```

Run QA again. Only when it passes and no limitation remains, set `status` to `success` and run the same QA one final time so `qa.json` describes the final result; otherwise keep `partial`. Confirm `qa.json.ok == true`, all contract files exist and are nonempty, and every required result field is present and non-null. `result.json` must describe this run's actual outputs, not the synthetic example.

## Failure handling

| Condition | Required action |
|-|-|
| No usable image-generation tool/call | Do not pretend a model ran. Keep any useful editable fallback, mark `partial`/`failed`, and record the exact limitation. |
| Model changes text, counts, meaning, orientation, or arrows | Reject those draft semantics; never import them into an editable source SVG. Retain source structure/geometry, adjust only style, and make a targeted new call if budget allows. |
| Asset identity is ambiguous | Do not guess. Use only explicitly allowed assets, record the ambiguity, and mark partial if it affects required output. |
| Existing style config is supplied | Extend it conservatively; preserve its version/tokens unless the case explicitly requests a new version. |
| PNG export fails | Keep SVG, record the renderer error, mark partial; do not rename another image to satisfy the path. |
| Source-preservation audit fails | Restore the authoritative source SVG and reapply only allowlisted styles. Never waive a text, node, edge, ID, geometry, or non-style difference. |
| QA or contract fails | Fix and rerun. Never edit `qa.json` to turn a failure into a pass. |
| Public/test data unavailable | Use only the current `/input` materials; do not fabricate cases, credentials, or scores. |

## Package resources

- `scripts/discover_case.py`: input and `output_contract` discovery.
- `scripts/validate_config.py` + `schemas/`: schema and cross-reference checks.
- `scripts/qa.py`: editable SVG, nodes/edges/text/style, PNG structure, generation provenance, and artifact/result contract QA.
- `scripts/build_result.py`: truthful result assembly with synthetic-run guard.
- `scripts/source_svg_style.py`: source-preserving style editor and final source-vs-output audit for annotated editable SVG.
- `scripts/package_qa.py`: text-package/frontmatter/size/type/symlink/credential checks.
- `scripts/selftest.py`: three-figure synthetic integration, v1 fault injections, source-preservation positive/negative tests; writes outside the package.
- `references/`: model-call, content/style, and SVG rules.
- `examples/minimal_series/`: hand-written synthetic fixtures, not formal answers and not evidence of model quality.
