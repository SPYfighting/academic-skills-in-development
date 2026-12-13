---
name: slide-template-layout-adapter
description: "Adapt an existing academic deck to real target PowerPoint layout/master/theme chains while preserving every source object's exact EMU geometry, z-order, content, direct formatting, image hashes, numbers, and notes. Confirm compatible placeholder idx/type mappings, retain unconfirmed mappings as editable local exceptions, and verify real PDF/PNG output. Use for minimal template migration without source-content reflow or font-color clearing."
---

# Slide template layout adapter

The only v1.3.0 behavior change relative to champion v1 is **source-geometry-first minimal target theme adaptation**. Scientific statements, tables, numbers, units, figure captions, source locators, uncertainty statements, direct formatting, and notes are carried forward without narrative generation, chart redrawing, object reflow, or direct font/color clearing.

## Non-negotiable runtime contract

1. Read the actual `/input/case.json`, `task.md`, source deck, and target template. Work under `/app/work`; write actual results to `/app/output`.
2. Preserve every original `output_contract` field and `case_id` in `/app/output/result.json`; never assume hidden contract keys.
3. Every source slide, including the last, must map to a layout that actually exists in the target file. Record its layout/master/theme part names and actual placeholder `idx/type` after reopening the PPTX.
4. Preserve every source object's coordinates, size, z-order, and content. Do not scale objects to the target canvas, run automatic text fitting, resize/reposition pictures, or batch-clear direct formatting.
5. Map a source placeholder only to an unused compatible target placeholder. Materialize its resolved source geometry before changing inheritance. If mapping is unconfirmed, retain the object as an editable local shape and record `placeholder_mapping_unconfirmed`; never fake a placeholder.
6. Use target layout/master background inheritance. Keep the source slide canvas so exact source EMU geometry is not clipped solely by a target page-size change.
7. Attempt real PDF and per-page PNG rendering. Missing/failed rendering preserves the editable PPTX and produces `partial`; missing/corrupt core artifacts or failed inheritance/content/geometry/z-order checks produce `failed`.
8. Save the unchanged source as `/app/work/last_valid_source.pptx`; never overwrite either input.

## Resolve either installation path in every shell

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/adapt_deck.py" ]; then
  SKILL_DIR=/app/submission
fi
test -f "$SKILL_DIR/scripts/adapt_deck.py"
```

The official evaluator installs at `/skills/weekly-skill`; `/app/submission` is the authoring/fallback path. Do not depend on the current directory or an environment variable from an earlier shell.

## 1. Run the sole package smoke

```bash
# preflight-smoke
python3 "$SKILL_DIR/scripts/preflight.py" --package "$SKILL_DIR" --smoke --report /app/work/preflight-smoke.json
```

This dependency-free audit checks text-only package limits, required files, frontmatter, syntax, credentials, and the single smoke marker. It does not test PowerPoint rendering or official cases.

## 2. Discover actual inputs

```bash
python3 "$SKILL_DIR/scripts/discover_case.py" \
  --case /input/case.json --input-dir /input --work-dir /app/work
```

Read `/app/work/case_profile.json`. Explicit case path keys containing `template` select the target; source/starting-deck paths select the source. Ambiguous or missing pairs stop with `failed`, not a guessed deck.

## 3. Inventory and map every page

```bash
python3 "$SKILL_DIR/scripts/map_deck.py" \
  --source /app/work/source.pptx --template /app/work/template.pptx \
  --case /input/case.json --work-dir /app/work
```

Use the actual paths from `case_profile.json`. Read `template_inventory.json`, `source_manifest.json`, and `adaptation_map.json`. If semantic review requires changes, create a reviewed override JSON and pass `--overrides`; only real target layout indices and compatible placeholder types/indices are accepted. See [references/layout-mapping.md](references/layout-mapping.md).

## 4. Adapt without source-content reflow

```bash
python3 "$SKILL_DIR/scripts/adapt_deck.py" \
  --source /app/work/source.pptx --template /app/work/template.pptx \
  --map /app/work/adaptation_map.json --work-dir /app/work --output-dir /app/output
```

The runner starts from the target template, retains its masters/layouts/themes, uses the source canvas, removes sample slides, and attaches every source slide to its mapped real layout. It removes only newly auto-cloned target placeholders on the blank slide, then deep-copies every source shape in original order with relationship remapping. Compatible placeholders retain source geometry while gaining target placeholder/theme inheritance. Unconfirmed placeholders become explicit local exceptions. Source background definitions are not copied; target layout/master background applies.

The saved file is reopened to verify every chain, placeholder mapping, exact recursive geometry at 0 EMU tolerance, top-level z-order, source paragraph/table/number/image/notes preservation, page bounds, full slide count, and the champion's native picture aspect-ratio QA. No v1 text-fitting or picture-containment routine is executed by this v4 path.

## 5. Render and inspect all pages

```bash
python3 "$SKILL_DIR/scripts/render_deck.py" \
  --pptx /app/output/presentation.pptx --output-dir /app/output \
  --expected-pages <actual source slide count>
```

Inspect every `slide-XX.png`, not only the cover or first three pages. Check clipping, overlap, wrapping, font substitution, titles, tables, sources, notes separately, footer/page consistency, figure aspect ratio, and the last slide. Source overflow can remain by design; record it rather than silently reflowing. `visual_review.json` explicitly says the script did not perform human visual review, so record actual external observations separately.

## 6. Build the dynamic result

```bash
python3 "$SKILL_DIR/scripts/build_result.py" \
  --case /input/case.json --output-dir /app/output \
  --field 'unknown_required_field={"value":"truthful runtime value"}'
```

Supply only real values for unknown mandatory fields. Unresolved mandatory fields remain present as `null` and force `partial`. Authoritative status/output/source fields cannot be overridden to hide failure. `result.json` links actual existing artifacts and records limitations and uncertainty; every adaptation-report limitation is propagated to both `limitations` and `uncertainties`.

## Outputs

| File | Purpose |
|---|---|
| `presentation.pptx` | Reopened editable adapted deck with real target inheritance and exact source geometry |
| `presentation.pdf`, `slide-XX.png` | Actual renderer output for every page |
| `adaptation_map.json` | Per-page slide/layout/master/theme, every object, placeholder mapping, and exceptions |
| `adaptation_report.json` | Inheritance, exact geometry, z-order, content, bounds, aspect, exception, and warning checks |
| `source_manifest.json` | Source paragraphs, numbers, image hashes, and exact notes used for preservation checks |
| `template_inventory.json` | All target masters/layouts and placeholder geometry |
| `changes.json` | Version `v1.3.0`, tag, source-canvas/background policy, and page-level changes |
| `render_report.json`, `visual_review.json` | Actual renderer facts and conservative automated review scope |
| `result.json` | Dynamic original contract, case identity, real outputs, status, sources, limitations |

## Boundaries

No narrative generation, source-claim inference, scientific rewriting, chart redraw, automatic theme design, source-content reflow, direct font/color normalization, or official performance claim. Source visual defects remain visible and disclosed. Relationship-preserving copies of complex objects can fail; such failures are explicit. LibreOffice output may differ from Microsoft PowerPoint. Synthetic examples are not formal cases or whiteboards.
