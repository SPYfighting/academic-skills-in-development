# Spec format

`spec.json` is the reproducible description of the figure. The renderer reads it; the agent writes it from the actual sources. Keep it in `/app/work/spec.json` and keep it in sync with the delivered figure.

## Top level

| Field | Type | Required | Meaning |
|-|-|-|-|
| `case_id` | string | yes | Case identifier from `case.json` or the task |
| `title` | string | no | Figure title |
| `task_type` | string | no | Usually `editable_relationship_schematic` |
| `canvas` | object | no | `width`, `height`, `background`; default 1200×800 white |
| `style` | object | no | Font, line width, node fill, palette |
| `panels` | array | no | Subfigures; default one panel `A` |
| `entities` | array | yes (unless `mode: edit`) | Scientific entities |
| `relations` | array | no | Directed or associative links |
| `groups` | array | no | Compartments or enclosing groups |
| `data` | array | no | Charts driven by actual values |
| `evidence` | array | yes | Source records |
| `uncertainties` | array | no | Known limits |
| `mode` | string | no | `generate` (default) or `edit` |
| `source_svg` | string | edit only | Existing editable SVG |
| `edit_operations` | array | edit only | Source-preserving operations |
| `output_contract` | object | no | Normally comes from `case_profile.json`; do not duplicate unless needed |

## Entity

```json
{
  "id": "E1",
  "label": "TLR4",
  "type": "receptor",
  "panel": "A",
  "evidence": ["EV2"],
  "x": null,
  "y": null,
  "color": null,
  "shape": null,
  "font_size": null
}
```

- `id` is unique and stable; use it in relation endpoints and evidence maps.
- `label` is the exact source wording. Preserve Greek letters, superscripts, and hyphens.
- `type` controls shape and legend: `stimulus`, `receptor`, `protein`, `gene`, `cell`, `compartment`, `process`, `outcome`, `small_molecule`.
- `x`/`y` are canvas coordinates for the node **center**. Leave them null for automatic layout; set them only when the source figure gives coordinates.
- `color` overrides the type color. Avoid overrides unless the source defines a color.
- `shape` overrides the type shape.
- `font_size` overrides the global text size.

## Relation

```json
{
  "id": "R1",
  "source": "E1",
  "target": "E2",
  "type": "activation",
  "label": "activates",
  "evidence": ["EV2"],
  "direction": "forward"
}
```

- `source` and `target` must be existing entity IDs.
- `type`: `activation`, `inhibition`, `binding`, `contains`, `sequence`, `transport`, `modification`, `association`, `unknown`.
- `label` is optional. Use the source's verb ("activates", "inhibits", "binds", "retains") or a short mechanism label.
- A self-loop is allowed but flagged as a warning.

## Group

```json
{"id": "G1", "label": "Cytoplasm", "members": ["E2", "E3", "E4"], "panel": "A"}
```

Groups draw a dashed enclosure around their members. The enclosure is a visual grouping, not proof of containment; record the containment evidence on the relevant `contains` relation or entity.

## Data panel

```json
{
  "id": "D1",
  "panel": "B",
  "chart": "bar",
  "title": "TNF mRNA",
  "x_label": "Condition",
  "y_label": "Fold change",
  "categories": ["WT", "TLR4-/-"],
  "series": [
    {"label": "LPS 0 h", "values": [1.0, 1.0], "color": "#0072B2"},
    {"label": "LPS 4 h", "values": [6.2, 1.4], "color": "#D55E00"}
  ],
  "y_min": 0,
  "y_max": 8,
  "evidence": ["EV4"]
}
```

- `chart`: `bar`, `grouped_bar`, `line`, `scatter`.
- `categories` and every series `values` must have the same length.
- Missing values are `null` and become gaps; never interpolate silently.
- `y_min`/`y_max` are optional; let the renderer choose otherwise.
- Every chart must cite the table or text that supplied its values.

## Scale bar

```json
{"id": "SB1", "panel": "A", "length": 10, "unit": "μm", "label": "10 μm", "pixel_length": 70}
```

- `length`/`unit` are the scientific value shown on the bar.
- `pixel_length` is the drawn length in SVG units; it is intentionally separate from the value.
- `x`/`y` are optional; omit them to place the bar at the bottom-left of the panel.
- The scale bar is a figure annotation, not a measurement of the image pixels.

## Evidence

```json
{"id": "EV2", "source": "figure03.pdf", "locator": "p. 4, Fig. 3B", "quote": "TLR4 is activated by LPS."}
```

- `id` is unique and stable.
- `source` is a file name or a stable source identifier.
- `locator` is a page, section, table row, figure panel, or SVG element id.
- `quote` is a short verbatim fragment or an exact value/unit. Do not paraphrase a quote as verbatim.
- If the source is an image that cannot be read reliably, say so in `uncertainties` instead of inventing a quote.

## Edit operations

```json
{"op": "replace_text", "old": "TNF", "new": "TNF-alpha"}
{"op": "replace_text", "id": "label-12", "new": "TNF-alpha"}
{"op": "set_attr", "id": "node-3", "attr": "fill", "value": "#D55E00"}
{"op": "move", "id": "node-3", "dx": 20, "dy": -10}
{"op": "remove", "id": "obsolete-arrow"}
{"op": "reverse_arrow", "id": "relation-R1"}
{"op": "add_text", "text": "New label", "x": 400, "y": 220, "font_size": 12}
```

- `replace_text` matches an exact normalized text string, or an element id.
- `reverse_arrow` accepts a path or a `<g>` containing the relation path; it moves the arrowhead to the other end.
- Every operation is recorded in `changes.json`; unmatched operations make the result `partial`.

## Output contract

`discover` copies the detected `output_contract` into `case_profile.json`. `render` copies each named field into the top level of `result.json`. If a required field cannot be filled, it is set to `null` and listed in `uncertainties`; the status becomes `partial`.

The standard outputs are always present under `outputs`:

```json
{
  "editable_source": "/app/output/figure.svg",
  "pdf": "/app/output/figure.pdf",
  "preview_png": "/app/output/figure.png",
  "evidence": "/app/output/evidence.json",
  "changes": "/app/output/changes.json",
  "qa": "/app/output/qa.json",
  "run_log": "/app/output/run.log"
}
```
