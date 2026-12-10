# Editable SVG and QA contract

The SVG is the final editable source, and PNG is its rendered preview.

## Required structure

```xml
<svg viewBox="0 0 W H" font-family="CONFIRMED FAMILY"
     data-style-version="STYLE VERSION"
     data-layout-orientation="PROTECTED ORIENTATION">
  <defs>...arrow markers...</defs>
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

Forbidden in final SVG: `<image>`, `<script>`, `<foreignObject>`, external asset dependencies, outlined-only scientific labels, and a screenshot of the model output. Vector paths are editable, but use simple shapes where they preserve the source semantics.

## Source-preserving style edit (v3)

For a restyle source, replacement source, or case-supplied addition that is already an **annotated editable SVG**, the source is the semantic and geometric authority. `scripts/source_svg_style.py` copies its XML tree and applies configured fill/stroke/text/typography/stroke-width/dash values to existing elements. It does not use model-draft geometry. The source file is never modified.

The final source-vs-output audit requires identical element order/count, all text and tail values, node/edge inventories, XML IDs, geometry, `data-*` semantics, marker attributes, and every other non-style attribute. Only these presentation properties may be added, removed, or changed:

```text
color, fill, fill-opacity, font-family, font-size, font-style, font-weight,
opacity, paint-order, stroke, stroke-dasharray, stroke-linecap, stroke-linejoin,
stroke-miterlimit, stroke-opacity, stroke-width, vector-effect
```

The same allowlist applies to declarations inside `style`. In particular, adding `display:none`, `visibility:hidden`, `transform`, or `clip-path` is not accepted as harmless styling. Changing `x`, `d`, `points`, `transform`, `viewBox`, `id`, `data-node-id`, `data-source`, or any other non-allowlisted attribute fails the audit.

Edit and then independently check the final file:

```bash
python3 "$SKILL_DIR/scripts/source_svg_style.py" \
  --source '/input/<figure-source.svg>' --output '/app/output/figures/<figure-id>.svg' \
  --mapping /app/work/asset_map.json --style /app/work/style.json \
  --figure-id '<figure-id>' --report '/app/work/source-preservation/<figure-id>.json'

python3 "$SKILL_DIR/scripts/source_svg_style.py" \
  --source '/input/<figure-source.svg>' --output '/app/output/figures/<figure-id>.svg' \
  --mapping /app/work/asset_map.json --style /app/work/style.json \
  --figure-id '<figure-id>' --check \
  --report '/app/work/source-preservation/<figure-id>-final.json'
```

The strict safe subset excludes DTD/entity-bearing SVG and requires the semantic annotations/layers already shown above. XML serialization may normalize namespace prefixes or empty-element spelling, but XML tag names, values and structure must remain equivalent. The editor does not infer missing IDs, repair a plain/raster source by redrawing it, compute full CSS, or prove scientific meaning. Those cases require honest limitations and visual review, not a claimed source-preserving success.

## QA coverage and limits

`scripts/source_svg_style.py --check` performs the source-vs-final preservation audit above. The unchanged v1 `scripts/qa.py` checks:

- mapping/style JSON schemas and cross-references;
- well-formed SVG, viewBox, semantic layers, unique ids, vector/live-text structure;
- exact node ids/counts, object/style/render mappings, palette fills, node labels;
- exact edge ids/source/target/kind/directedness and marker presence;
- protected text, font declarations, orientation, style version;
- PNG signature, chunk CRCs, dimensions, IDAT and IEND;
- completed per-figure generation records and real-vs-synthetic guard;
- case-required artifact paths and mandatory non-null `result.json` fields.

It does not compare pixels, recognize scientific mechanisms, prove that an asset is semantically appropriate, detect every overlap, or verify actual font availability. The Harness Agent must inspect final PNGs and record `visual_review.status: passed` only after doing so. Generation provenance is an audit record, not cryptographic proof of a tool call; truthful recording remains mandatory.
