# Content protection and style reuse rules

## Freeze before generation

For each source/replacement figure, inspect and record:

1. Scientific meaning of every object and the statements/relations the figure communicates.
2. Exact visible labels, symbols, numbers, signs, units, capitalization, Greek letters, and subscripts.
3. Layout orientation (`left-to-right`, `right-to-left`, `top-to-bottom`, `bottom-to-top`, `radial`, `grid`, or explicitly `free`). Orientation is protected even when a model proposes a more fashionable layout.
4. Node count and stable node identity. Multiple instances may reuse one object id, but each instance has its own node id.
5. Every edge's source, target, kind, directedness, and optional label. An arrowhead is semantic; do not add one to an undirected relation or reverse a directed relation.
6. Required asset ids and occurrence counts. Similar appearance does not establish interchangeability.

`protected_text` is automatically checked as normalized text within live SVG `<text>` elements. `scientific_statements` require agent visual review; their presence in JSON alone is not verification.

## Asset → object → figure chain

- **Asset** is a supplied file/reference with stable id and path.
- **Object** is the scientific entity/concept, with meaning, allowed asset ids, style token, and render token.
- **Figure node** is an occurrence of an object in a specific figure.
- **Figure** carries operation, source, orientation, protected content, node/edge inventory, and output paths.

Reuse the same object mapping in every panel. A replacement may change content only where the case says so; it inherits the confirmed visual system. An addition obtains its scientific content from the case, not by extrapolating an existing figure.

Authority is operation-specific: restyle uses the existing source SVG; replace uses the replacement source plus explicit case changes; add uses only case-supplied new content. When that authority is an annotated editable SVG, its elements, text, nodes, edges, XML IDs and geometry remain authoritative even if the model draft disagrees. The draft supplies visual reference only, and style tokens are applied without redrawing the source.

## Explicit tokens

Style is data, not adjectives. Record palette hex values, font family/sizes/weight, line widths/dashes, layout spacing/background, and per-object geometry/icon/fill/stroke/text/line style. `version` identifies the reusable series configuration. Every figure's `style_version` must match it.

A `render_token` stabilizes the drawing variant for an object (for example `rounded-vessel-v1`), while `style_token` selects its palette/geometry rule. Reusing only a color is insufficient: the same object also retains its icon/geometry language.

## Change matrix

| Operation | Scientific baseline | Style baseline | Required action |
|-|-|-|-|
| `preserve` | Existing figure | Existing confirmed config | Keep content and configuration; export only as required |
| `restyle` | Existing figure/source SVG | Confirmed series config | Actual model visual-reference call; for annotated editable SVG, source-preserving style-only edit |
| `replace` | Replacement source plus explicit case changes | `inherits_from` existing figure | Do not carry over obsolete source content; style a replacement SVG source-preservingly, otherwise retain v1 reconstruction; do not create a new style |
| `add` | New content explicitly supplied by case | `inherits_from` existing figure | Reuse existing objects/assets/tokens unless new ones are supplied; use a case-supplied editable SVG when present, otherwise retain v1 reconstruction |

When a case supplies an existing mapping/style file, treat it as the baseline and extend it rather than replacing identifiers gratuitously. Preserve unresolved ambiguities in `limitations`.
