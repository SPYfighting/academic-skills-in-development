---
name: source-bound-schematic
description: "Create or edit source-bound scientific relationship schematics and multi-panel figures as editable SVG, PDF, and PNG, with per-element evidence, data-driven legends, and export QA. Use for mechanism diagrams, pathway/flow diagrams, and figures that must trace every entity, arrow, value, and label back to supplied papers, tables, or an editable source. Do not use for decorative illustrations, poster layout, or statistical analysis."
---

# Source-bound schematic

Build a figure that a reviewer can audit: every entity, relation, direction, value, unit, and legend entry points to a source record; text stays editable; the exported PDF/PNG matches the SVG.

This skill is for the Bohrium Playground "scientific diagram generation and editing" workorder and similar tasks. The platform supplies hidden cases; do not assume one `case.json` schema. Discover the actual files first.

## Contract

Inputs at execution time:

- `/input/case.json` — case id, task type, source paths, constraints, and usually `output_contract`.
- `/input/task.md` — the case-specific instruction. This is the authority when `case.json` is ambiguous.
- Source files — PDF, CSV/TSV/XLSX, SVG/PPTX, images, notes.

Required outputs under `/app/output`:

| File | Content |
|-|-|
| `result.json` | `case_id`, status, outputs, evidence summary, checks, uncertainties; also every field named by `output_contract` |
| `figure.svg` | Editable vector source with live `<text>`, semantic groups, and evidence IDs |
| `figure.pdf` | Print-ready vector export; fonts embedded when the renderer supports it |
| `figure.png` | 300 dpi preview for visual inspection |
| `evidence.json` | Evidence records and entity/relation/data → evidence maps |
| `changes.json` | Source-preserving edit operations (or an empty generation log) |
| `qa.json` | Structural, text, overlap, legend, and export checks |
| `run.log` | Actual commands, renderer fallbacks, and failures |

Work in `/app/work`. Keep intermediate files there. Never present a partial render as complete.

## Non-negotiables

1. **No invented science.** Do not add genes, concentrations, time points, units, sample sizes, or values that are absent from the sources. If a value is unreadable or missing, mark it as uncertain and continue with the defensible part.
2. **Every semantic object carries evidence.** Each entity, relation, and data panel references one or more evidence IDs. Each evidence record has `source`, `locator` (page, section, row, or element id), and a short `quote` or `value`.
3. **Direction and grammar are part of correctness.** Activation is an arrow; inhibition is a T-bar; binding is a dot; containment is a dashed enclosure. Never draw inhibition as activation or reverse an upstream/downstream arrow.
4. **Text is live.** Use `<text>`/`<tspan>`, not outlined letters or a screenshot. Keep one line per text run where possible.
5. **Preserve an editable source when one is supplied.** If the case provides an SVG (or another editable figure) and asks for an edit, use `mode: "edit"` and edit the existing elements. Do not redraw the whole figure.
6. **Data drives the chart.** Plot only values present in a table or an explicit source. A raster chart is not a data table; do not digitize values from pixels unless the task explicitly authorizes it.
7. **Report limits.** Missing sources, unresolved conflicts, unsupported formats, and failed exports go into `uncertainties` and set `status` to `partial`.

## Workflow

### 1. Discover the case

```bash
python scripts/run.py discover --input /input --work /app/work
```

Read `/app/work/case_profile.json` and `/input/task.md`. The profile lists every file, text previews, table samples, SVG text, and the detected `output_contract`.

### 2. Read the actual sources

- PDF: read the text layer and the relevant figure pages. If only an image is supplied, inspect it visually; do not infer numbers.
- Tables: read the header and rows; record units and the exact row range.
- Existing SVG/PPTX: list text elements, object ids, and arrow markers before editing.
- Notes/Markdown: quote the sentence that supports each relation.

If the source labels conflict with the task's domain label, trust the source.

### 3. Write `/app/work/spec.json`

If the case is mainly notes plus a table, create a draft first:

```bash
python scripts/run.py autospec --input /input --work /app/work
```

Review `/app/work/spec.auto.json` against the sources, fix wrong entities/arrows, then copy it to `spec.json`. The draft only recognizes explicit verbs such as activates, inhibits, binds, transports, and phosphorylates; it does not replace reading the source.

Use `templates/spec.template.json` and `references/spec-format.md` for a manual spec. Minimum viable spec:

```json
{
  "case_id": "case-001",
  "title": "LPS-induced inflammatory signalling",
  "panels": [{"id": "A", "title": "Mechanism"}, {"id": "B", "title": "Expression"}],
  "entities": [
    {"id": "E1", "label": "LPS", "type": "stimulus", "panel": "A", "evidence": ["EV1"]},
    {"id": "E2", "label": "TLR4", "type": "receptor", "panel": "A", "evidence": ["EV2"]},
    {"id": "E3", "label": "NF-kB", "type": "protein", "panel": "A", "evidence": ["EV3"]}
  ],
  "relations": [
    {"id": "R1", "source": "E1", "target": "E2", "type": "activation", "label": "activates", "evidence": ["EV2"]},
    {"id": "R2", "source": "E2", "target": "E3", "type": "activation", "label": "activates", "evidence": ["EV3"]}
  ],
  "data": [
    {"id": "D1", "panel": "B", "chart": "bar", "title": "TNF mRNA",
     "x_label": "Condition", "y_label": "Fold change",
     "categories": ["WT", "TLR4-/-"], "series": [{"label": "LPS 4 h", "values": [6.2, 1.4]}],
     "evidence": ["EV4"]}
  ],
  "evidence": [
    {"id": "EV1", "source": "notes.md", "locator": "p1", "quote": "LPS stimulates TLR4."},
    {"id": "EV2", "source": "notes.md", "locator": "p1", "quote": "LPS activates TLR4."},
    {"id": "EV3", "source": "notes.md", "locator": "p2", "quote": "TLR4 activates NF-kB."},
    {"id": "EV4", "source": "expression.csv", "locator": "rows 2-3", "quote": "TNF mRNA, 4 h"}
  ],
  "uncertainties": []
}
```

Do not leave placeholders in the final spec. If a field is unknown, omit it and record the reason in `uncertainties`.

### 4. Render and export

```bash
python scripts/run.py render \
  --spec /app/work/spec.json \
  --input /input \
  --work /app/work \
  --output /app/output
```

The renderer lays out panels, draws semantic nodes and edges, builds charts from the supplied values, exports PDF/PNG with fallbacks, runs QA, and writes `result.json`.

If the agent cannot finish a reviewed `spec.json` in time, `python scripts/run.py all --input /input --work /app/work --output /app/output` will generate a conservative draft from notes/tables and render it as `partial`. Review that draft and replace it when possible; do not present the draft as a fully verified result.

### 5. Inspect the preview

Open `figure.png` and check:

- arrows point from the correct source to the correct target;
- inhibition ends in a T-bar, not an arrowhead;
- no node, label, panel, or chart overlaps;
- every entity name and unit matches the source;
- legend categories and colors match the figure;
- multi-panel labels and subfigure numbering are present;
- the chart's x/y labels and tick units are correct.

If anything is wrong, edit `spec.json` (or the edit operations) and rerun. Do not edit the generated SVG by hand and leave `spec.json` stale; the spec must reproduce the figure.

### 6. Finalize

Read `/app/output/result.json`:

- `status: success` — all checks passed and no material uncertainty.
- `status: partial` — usable output with explicit limits. This is honest and acceptable; do not relabel it success.
- `status: failed` — no valid figure. Explain the blocking input in `errors`.

Confirm every `output_contract` field exists. If the contract names exact artifact paths, copy the produced files to those paths and keep the canonical files as well. If a required field is `null`, either fill it or explain it in `uncertainties`.

## Source-preserving edit mode

When the task asks to modify an existing editable figure, first inventory the source and create an ID-annotated copy:

```bash
python scripts/run.py inventory --svg figure03.svg   --out /app/work/svg_inventory.json --prepared /app/work/source_with_ids.svg
python scripts/run.py editplan --inventory /app/work/svg_inventory.json   --task /input/task.md --out /app/work/edit_plan.json
```

`svg_inventory.json` lists text labels, path endpoints, arrow markers, and the nearest node at each arrow end. `edit_plan.json` turns explicit requests such as "replace X with Y" or "reverse the arrow between A and B" into edit operations. Review the plan; use `source_with_ids.svg` as the source so the ids resolve.

Then use:

```json
{
  "mode": "edit",
  "source_svg": "figure03.svg",
  "edit_operations": [
    {"op": "replace_text", "old": "TNF", "new": "TNF-alpha"},
    {"op": "reverse_arrow", "id": "relation-R1"},
    {"op": "set_attr", "id": "legend-item-2", "attr": "fill", "value": "#D55E00"}
  ]
}
```

Supported operations: `replace_text`, `set_attr`, `move`, `remove`, `reverse_arrow`, `add_text`. Every operation is recorded in `changes.json` with the matched element and old/new value. If an operation does not match, the result becomes `partial`; inspect `changes.json` and correct the id or text.

For PPTX sources, use `python-pptx` when available and edit named shapes and text runs. If the available tooling cannot preserve the source, say so and produce an editable SVG reconstruction marked as a fallback.

## Diagram grammar

| Relation | Visual |
|-|-|
| `activation` | solid blue arrow |
| `inhibition` | solid orange line ending in a perpendicular bar |
| `binding` | line ending in a small dot |
| `contains` | dashed gray enclosure, no arrowhead |
| `sequence` | numbered arrow in flow order |
| `transport` | dashed arrow |
| `modification` | arrow labeled with the modification (for example, "P") |
| `association` | plain gray line, no arrowhead |

Node types: `stimulus`, `receptor`, `protein`, `gene`, `cell`, `compartment`, `process`, `outcome`, `small_molecule`. The renderer assigns a stable color per type and builds the legend from the types actually used.

See `references/diagram-grammar.md` for layout and labeling rules.

## Failure handling

| Situation | Action |
|-|-|
| No `case.json` | Use `task.md` and the files present; record the missing contract in `uncertainties` |
| No tabular data for a requested chart | Do not invent values; omit the chart or draw a clearly labeled schematic with no numeric axis, and mark partial |
| Only a raster figure | Reconstruct from the text/table evidence if possible; label the reconstruction; do not OCR numbers as measurements |
| Vector PDF source | Run `python scripts/run.py convert --pdf figure03.pdf --out /app/work/source.svg`, then inventory/edit the converted SVG. If the PDF text is outlined (no `<text>` in the SVG), regenerate from the extracted text and mark the lost source preservation |
| Editable source missing | Fall back to generation; record the lost source-preservation |
| PPTX/DOCX/XLSX source | Convert to PDF with LibreOffice, then to SVG with `pdftocairo`, then inventory/edit; record the conversion chain |
| Font missing | Use the reported fallback font; inspect the PNG; record the substitution |
| PDF/PNG export fails | Try the next renderer; if all fail, keep the SVG and mark partial with the exact error |
| Conflicting sources | Prefer the primary paper/table; record both statements and the choice |

## Files

- `scripts/run.py` — discovery, rendering, export, QA, result assembly.
- `scripts/model.py` — spec normalization and validation.
- `scripts/render.py` — layout and SVG generation.
- `scripts/chart.py` — dependency-free SVG charts.
- `scripts/export.py` — PDF/PNG fallbacks (cairosvg, rsvg-convert, Chromium, Inkscape, LibreOffice, svglib).
- `scripts/qa.py` — structural and export checks.
- `scripts/svgedit.py` — source-preserving SVG edits.
- `references/spec-format.md` — every spec field and edit operation.
- `references/diagram-grammar.md` — relation grammar and layout rules.
- `references/qa-checklist.md` — what to inspect and how to fix it.
- `examples/minimal_case/` — a complete synthetic example (not a formal test case).
