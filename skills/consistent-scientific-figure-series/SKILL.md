---
name: consistent-scientific-figure-series
description: "Reuse supplied assets and explicit style tokens to restyle, replace, or extend a scientific figure series while preserving scientific meaning, exact labels, layout orientation, node counts, and edge direction. Use when a Harness Agent must actually call the environment image-generation/edit model and deliver editable SVG, PNG previews, reusable asset-object-figure mappings, style configuration, generation provenance, QA, and a case-compliant result.json. Not for inventing scientific content or returning prompt advice without generated artifacts."
---

# Consistent scientific figure series

Produce actual files, not recommendations. The model call, content-protection map, editable SVG, exported PNG, reusable configurations, and `result.json` are separate deliverables; none substitutes for another.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, all supplied figures/assets, and `environment/resources.yaml` when present. The case-specific `task.md` and `output_contract` override the canonical names below.
- Work in `/app/work`; write final artifacts under `/app/output`.
- Canonical outputs: one `.svg` and `.png` per figure, `asset_map.json`, `style.json`, `generation_runs.json`, `qa.json`, and `result.json`. Copy/rename to every exact path required by `output_contract`.
- Scripts use only Python 3 standard library. `SKILL_DIR` below means the mounted skill directory, normally `/skills/weekly-skill`.
- Never use `--allow-synthetic` in a real Harness run. It exists only for the checked-in hand-written test fixture.

## Non-negotiable gates

1. **Actually invoke the image model.** Resolve the environment's image generation/edit tool and call it for every restyled, replaced, or added figure. A prompt, SVG alone, or deterministic script is not a model call. For an available `generate_image`-compatible tool, pass the concrete prompt, every required asset/reference in `reference_images`, and a real `/app/work/model/...png` destination. Otherwise call the equivalent tool named by the Harness. Record what was actually returned; never invent a model name, request id, or successful result.
2. **Use the model result.** Inspect every returned draft and use it as the visual basis for that figure's editable SVG and final PNG. Keep drafts in `/app/work/model/`; do not leave an unused model call as decorative compliance.
3. **Protect content before styling.** Freeze scientific statements, exact labels/numbers/units, layout orientation, node count/identity, edges and direction, and required asset/object counts in `asset_map.json`. Style may change; these facts may not unless the case explicitly replaces them.
4. **Reuse identity.** An asset maps to a scientific object, and that object maps into every relevant figure. The same object keeps `asset_ids`, `style_token`, and `render_token` across the series. Do not substitute a visually similar but unapproved asset.
5. **Editable delivery.** Final SVG has real vector shapes and live `<text>`/`<tspan>`, not a raster wrapper, outlined labels, scripts, or `foreignObject`. Final PNG is rendered from the final SVG so the two representations agree.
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

Derive tokens from the supplied reference rather than a generic “top-journal” look. Palette values are hex colors; object rules name geometry, icon, fill/stroke/text palette tokens, and line style. Typography and strokes are explicit. `layout.margin` and `layout.background` are optional per case: when supplied they are enforced (`margin` as the minimum content-to-canvas gap, `background` as a palette key, hex value, or basic CSS colour name such as `white`); when absent the binding records an exemption instead of guessing. Read `references/content-and-style-rules.md`.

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

### 4. Build editable final figures from the inspected drafts

Create `/app/output/figures/<figure-id>.svg` following `references/svg-contract.md`. Reconstruct editable shapes and text from the model draft plus the authoritative input; do not embed the draft as `<image>`. Retain stable node and edge IDs and the required `data-*` semantics so the mapping is auditable. Keep decorative marks outside semantic node groups so they do not inflate node counts.

Immediately after each SVG is written, and again after any later SVG edit, bind the declared tokens with this fixed command pair:

```bash
python3 "$SKILL_DIR/scripts/style_bind.py" --apply \
  --style /app/output/style.json --mapping /app/output/asset_map.json --output /app/output
python3 "$SKILL_DIR/scripts/style_bind.py" --check \
  --style /app/output/style.json --mapping /app/output/asset_map.json --output /app/output
```

`--apply` is idempotent and rewrites only `fill`, `stroke`, `stroke-width`, `font-size`, `font-family`, `font-weight`, and `stroke-dasharray` on the annotated semantic subset, plus a `transform="translate(dx, dy)"` when a whole top-level unit must move to satisfy `layout.margin`:

- each node label's `font-size` and text `fill`, the first (main) graphic inside each node group (`stroke`, `stroke-width`), and each edge's stroke, width, and arrowhead `fill`;
- the title text (`data-text-role="title"` or `id="title"`) uses `typography.title_size`; the annotation text (`data-text-role="annotation"` or `id="annotation"`) uses `typography.annotation_size` — the role label decides, never the current font size;
- the root background rect (`data-role="background"`) takes the colour resolved from `layout.background` through a palette key, `#RRGGBB`, or a basic CSS name such as `white`;
- every measured top-level unit keeps at least `layout.margin` to the canvas edge, measured from element geometry with an estimated text box; repair translates the whole unit, keeping relative positions, and records before/after gaps.

It never adds or removes elements and never changes ids, `data-*`, text content, or geometry; it refuses inline `display`/`visibility` with exit 2. `--check` exits 1 while a blocking deviation remains. `none`/`url(#...)` paints are exemptions; untagged text outside node groups is advisory only, and icon sub-elements inside a node group are not restyled. If a case's `layout.margin` or `layout.background` is missing or unresolvable, that binding is skipped and recorded as an exemption — never guessed, never a failure.

Export each final SVG to its mapped PNG using an available renderer (for example CairoSVG, `rsvg-convert`, Inkscape, or the environment renderer). Record renderer fallbacks in generation notes/limitations. Do not submit a PNG that came from a different draft than the final SVG. If `style_bind.py --apply` changed anything, export that SVG again so the PNG matches it.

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

Repair the SVG/configuration and export again, then rerun QA. A semantic change requested by the case must update both the map and SVG; an unrequested semantic change is a failure, not an improvement. After every real model run and visual review passes, set in `result.json`:

```json
"visual_review": {"status":"passed","reviewer":"harness-agent","figures":["...actual ids..."]}
```

Run QA again. Only when it passes and no limitation remains, set `status` to `success` and run the same QA one final time so `qa.json` describes the final result; otherwise keep `partial`. Confirm `qa.json.ok == true`, all contract files exist and are nonempty, and every required result field is present and non-null. `result.json` must describe this run's actual outputs, not the synthetic example.

## Failure handling

| Condition | Required action |
|-|-|
| No usable image-generation tool/call | Do not pretend a model ran. Keep any useful editable fallback, mark `partial`/`failed`, and record the exact limitation. |
| Model changes text, counts, meaning, orientation, or arrows | Reject the draft semantically; preserve the source checklist in the editable reconstruction and make a targeted new call if budget allows. |
| Asset identity is ambiguous | Do not guess. Use only explicitly allowed assets, record the ambiguity, and mark partial if it affects required output. |
| Existing style config is supplied | Extend it conservatively; preserve its version/tokens unless the case explicitly requests a new version. |
| PNG export fails | Keep SVG, record the renderer error, mark partial; do not rename another image to satisfy the path. |
| QA or contract fails | Fix and rerun. Never edit `qa.json` to turn a failure into a pass. |
| `style_bind.py --check` reports style drift | Rerun `--apply`, export the affected PNG again, then `--check`. Never hand-edit `qa.json`, the SVGs' `data-*`, or the binding report to clear it; when `--apply` refuses (exit 2), fix the SVG or the style config instead. |
| Public/test data unavailable | Use only the current `/input` materials; do not fabricate cases, credentials, or scores. |

## Package resources

- `scripts/discover_case.py`: input and `output_contract` discovery.
- `scripts/validate_config.py` + `schemas/`: schema and cross-reference checks.
- `scripts/qa.py`: editable SVG, nodes/edges/text/style, PNG structure, generation provenance, and artifact/result contract QA; includes the token-binding checks.
- `scripts/style_bind.py`: standalone `--check`/`--apply` style-token binding (node, edge, title/annotation size, background fill, per-unit margin) with byte-level, idempotent repair.
- `scripts/build_result.py`: truthful result assembly with synthetic-run guard.
- `scripts/package_qa.py`: text-package/frontmatter/size/type/symlink/credential checks.
- `scripts/selftest.py`: three-figure synthetic integration, binding, and negative tests; writes outside the package.
- `references/`: model-call, content/style, and SVG rules.
- `examples/minimal_series/`: hand-written synthetic fixtures, not formal answers and not evidence of model quality.
