# Editable SVG and QA contract

The SVG is the final editable source, and PNG is its rendered preview.

## Required structure

```xml
<svg viewBox="0 0 W H" font-family="CONFIRMED FAMILY"
     data-style-version="STYLE VERSION"
     data-layout-orientation="PROTECTED ORIENTATION">
  <defs>...arrow markers...</defs>
  <rect width="W" height="H" fill="RESOLVED PALETTE HEX" data-role="background"/>
  <text id="title" data-text-role="title" ...>SERIES TITLE</text>
  <text id="annotation" data-text-role="annotation" ...>SCOPE NOTE</text>
  <g id="layer-edges">
    <g data-edge-id="E1" data-source="N1" data-target="N2"
       data-edge-kind="CASE RELATION" data-directed="true">
      <path ... marker-end="url(#arrow)"/>
    </g>
  </g>
  <g id="layer-nodes">
    <g data-node-id="N1" data-object-id="OBJECT ID"
       data-style-token="STYLE TOKEN" data-render-token="RENDER TOKEN">
      <rect ... fill="RESOLVED PALETTE HEX"/>
      <text ...>EXACT PROTECTED LABEL</text>
    </g>
  </g>
</svg>
```

Use stable unique XML `id` attributes where practical. Keep decorative shapes outside semantic node groups. Every semantic node has exactly one `data-node-id`; QA counts these markers rather than all shapes. Every expected edge has exactly one `data-edge-id` with source/target/kind/directed attributes. Directed edges have `marker-end`; undirected edges do not.

Text remains live and editable. Labels inside a node group must exactly match the map after whitespace normalization. Root/inherited `font-family` must match `style.json`; each node shape's resolved fill must match the mapped palette token. Do not use CSS that hides semantic differences from the deterministic checker.

## Style bindings

`scripts/style_bind.py` binds the declared tokens to the semantic subset, so a style cannot drift silently while the JSON still claims it:

- each node group's label `<text>` (the text whose normalized content contains the mapped node label) uses `typography.label_size` and resolves `fill` to `object_styles.<token>.text_color`;
- the first graphic element inside a node group is the main object shape; its `stroke` resolves to `object_styles.<token>.stroke` and its `stroke-width` to `strokes.default_width`. Any further shapes in the group are icons or decorations and are never restyled;
- each edge shape uses `strokes.color` (palette key, default `accent`) for `stroke` and `strokes.arrow_width` for `stroke-width`; the `fill` of the paths inside its `marker-end` marker must match that same edge colour;
- a text element carrying the labelled role `data-text-role="title"` (or `id="title"`) uses `typography.title_size`, and `data-text-role="annotation"` (or `id="annotation"`) uses `typography.annotation_size`. Roles come from those labels, never from guessing a font size; untagged text stays advisory;
- the root-level background rectangle (marked `data-role="background"`, `id="background"`, or structurally covering the whole viewBox) uses the colour resolved from `layout.background` — a palette key, a `#RRGGBB` value, or a basic CSS name such as `white`;
- every measured top-level unit (a root-level `<g>`, root-level shape, or role-tagged root-level text, background excluded) keeps a minimum gap of `layout.margin` to the canvas edge. The box comes from element geometry plus an estimated text height (`0.8` em ascent, `0.2` em descent) and width (`0.6` em per character, honouring `text-anchor`); paths use a control-point box. Untagged text is not measured.

`--apply` repairs a violating margin by translating the whole unit with `transform="translate(dx, dy)"` (composed in front of any existing translate), so relative positions inside the unit do not change; before/after gaps are recorded. `--apply` rewrites only the whitelisted presentation properties plus that translation, refuses inline `display`/`visibility`, and is idempotent, so a second run leaves byte-identical files. `none` and `url(#...)` paints are exemptions. A missing or unresolvable `layout.margin` / `layout.background`, an unmeasurable unit, or an unsupported non-translate transform on a unit is skipped and recorded as an exemption rather than failing.

Forbidden in final SVG: `<image>`, `<script>`, `<foreignObject>`, external asset dependencies, outlined-only scientific labels, and a screenshot of the model output. Vector paths are editable, but use simple shapes where they preserve the source semantics.

## QA coverage and limits

`scripts/qa.py` checks:

- mapping/style JSON schemas and cross-references;
- well-formed SVG, viewBox, semantic layers, unique ids, vector/live-text structure;
- exact node ids/counts, object/style/render mappings, palette fills, node labels;
- exact edge ids/source/target/kind/directedness and marker presence;
- protected text, font declarations, orientation, style version;
- token binding of node label size/colour, main-shape stroke, edge/arrow colour and width, title/annotation size, background fill, and per-unit margin, with `style_bind:<figure>:<id>:<binding>` blockers and advisory/exemption lists;
- PNG signature, chunk CRCs, dimensions, IDAT and IEND;
- completed per-figure generation records and real-vs-synthetic guard;
- case-required artifact paths and mandatory non-null `result.json` fields.

It does not compare pixels, recognize scientific mechanisms, prove that an asset is semantically appropriate, detect every overlap, or verify actual font availability. The Harness Agent must inspect final PNGs and record `visual_review.status: passed` only after doing so. Generation provenance is an audit record, not cryptographic proof of a tool call; truthful recording remains mandatory.
