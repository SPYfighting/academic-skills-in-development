---
name: slide-template-layout-adapter
description: "Adapt every slide of an existing academic deck to a real target PowerPoint master/layout/placeholder inheritance chain using explicit placeholder idx/type mappings, target-theme-driven font/size/color normalization with preserved scientific run semantics, exact text/notes/source preservation, editable fallbacks, and real PDF/PNG verification. Use for template migration and whole-deck format adaptation, not narrative generation, scientific rewriting, chart redraws, or prepared answers."
---

# Slide template layout adapter

The v1.2.0 behavior retains real `slide → layout → master` plus placeholder `idx/type` mapping across the whole source deck and adds target-theme-driven font family/size/color normalization for safely identified text placeholders/plain text boxes. Scientific statements, numbers, units, figure captions, source locators, uncertainty statements, notes, and local superscript/subscript/emphasis semantics are carried forward without narrative generation or chart redrawing.

## Non-negotiable runtime contract

1. Read the actual `/input/case.json`, `task.md`, source deck, and target template. Work under `/app/work`; write actual results to `/app/output`.
2. Preserve every original `output_contract` field and `case_id` in `/app/output/result.json`; never assume hidden contract keys.
3. Every source slide, including the last, must map to a layout that actually exists in the target file. Record its layout/master part names and actual placeholder `idx/type` after reopening the PPTX.
4. Do not call a free text box a placeholder. A missing layout slot requires an explicit editable fallback, reason, local override, limitation, and `partial` status.
5. Preserve scientific content, notes, and local run semantics exactly. Clear source direct font family/size/solid color only on safe text placeholders/plain text boxes; preserve bold/italic/underline/strike/capitalization/baseline. Record symbol fonts, non-solid fills, unresolved links, and unconfirmed inheritance as local exceptions. Do not delete overflowing text, stretch/crop scientific figures, generate a new narrative, redraw charts, or claim scientific quality from technical checks.
6. Attempt real PDF and per-page PNG rendering. Missing/failed rendering preserves the editable PPTX and produces `partial`; missing/corrupt core artifacts or failed inheritance/content checks produce `failed`.
7. Save the unchanged source as `/app/work/last_valid_source.pptx`; never overwrite either input.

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

Use the actual paths from `case_profile.json` in the command. Read `template_inventory.json`, `source_manifest.json`, and `adaptation_map.json`. If semantic review requires changes, create a reviewed override JSON and pass `--overrides`; only real target layout indices and compatible placeholder types/indices are accepted. See [references/layout-mapping.md](references/layout-mapping.md).

## 4. Adapt the complete editable deck

```bash
python3 "$SKILL_DIR/scripts/adapt_deck.py" \
  --source /app/work/source.pptx --template /app/work/template.pptx \
  --map /app/work/adaptation_map.json --work-dir /app/work --output-dir /app/output
```

The runner starts from the target template, removes sample slides without removing masters/layouts, adds every source slide with its mapped real layout, fills compatible placeholders, and restores notes. Safe text is copied as paragraph/run XML, then direct `latin/ea/cs`, `sz`, and `solidFill` are removed for target inheritance. Real placeholders use layout→master inheritance; plain fallback/auxiliary text boxes require confirmed master `otherStyle` plus theme. Local semantic attributes are retained and checked by source/target signatures after reopen. Symbol fonts and non-solid fills remain disclosed exceptions; external text links are rebound, while internal/unresolved links remain visible text with an exception.

Both placeholder and fallback pictures use native pixel width/height for containment; fallback `add_picture` is not given forced dimensions. Auxiliary editable objects use v1's unchanged relationship-preserving copy function. The saved file is reopened to verify every chain, placeholder mapping, theme normalization/local semantics, source paragraph/number/image/notes multiset, page bound, full slide count, and picture aspect ratio. Native/display relative error above 1%, any crop, or failed theme/content/inheritance verification is a core failure.

Text wraps first. Estimated overflow applies recorded local sizes only: title 30→18 pt and body 20→14 pt. At the minimum, unresolved overflow remains an explicit limitation; text is never hidden or deleted.

## 5. Render and inspect all pages

```bash
python3 "$SKILL_DIR/scripts/render_deck.py" \
  --pptx /app/output/presentation.pptx --output-dir /app/output \
  --expected-pages <actual source slide count>
```

Inspect every `slide-XX.png`, not only the cover or first three pages. Check clipping, overlap, wrapping, font substitution, titles, sources, notes separately, footer/page consistency, figure aspect ratio, and the last slide. Record human observations separately if performed; `visual_review.json` explicitly says the script did not perform human visual review.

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
| `presentation.pptx` | Reopened editable adapted deck with real target inheritance |
| `presentation.pdf`, `slide-XX.png` | Actual renderer output for every page |
| `adaptation_map.json` | Per-page slide/layout/master and actual placeholder idx/type or explicit fallback |
| `adaptation_report.json` | Full-deck inheritance, theme normalization/semantic checks, local exceptions, content, bounds, overflow, fallback, and warning checks |
| `source_manifest.json` | Source paragraphs, numbers, image hashes, and exact notes used for preservation checks |
| `template_inventory.json` | All target masters/layouts and placeholder geometry |
| `changes.json` | Version `v1.2.0`, tag, local overrides, theme exceptions, and page-level changes |
| `render_report.json`, `visual_review.json` | Actual renderer facts and conservative automated review scope |
| `result.json` | Dynamic original contract, case identity, real outputs, status, sources, limitations |

## Boundaries

No narrative generation, source-claim inference, scientific rewriting, chart redraw, SmartArt/OLE/animation reconstruction, automatic theme design, or official performance claim. Relationship-preserving copies of complex objects can fail; such failures are reported. Theme checks cover direct XML formatting and structural inheritance, not every renderer's effective font substitution; disclosed exceptions mean absolute uniformity is not claimed. Geometry/fit checks are estimates and LibreOffice output may differ from Microsoft PowerPoint. Synthetic examples are not formal cases or whiteboards.
