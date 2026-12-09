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

## QA coverage and limits

`scripts/qa.py` checks:

- mapping/style JSON schemas and cross-references;
- well-formed SVG, viewBox, semantic layers, unique ids, vector/live-text structure;
- exact node ids/counts, object/style/render mappings, palette fills, node labels;
- exact edge ids/source/target/kind/directedness and marker presence;
- protected text, font declarations, orientation, style version;
- PNG signature, chunk CRCs, dimensions, IDAT and IEND;
- completed per-figure generation records and real-vs-synthetic guard;
- case-required artifact paths and mandatory non-null `result.json` fields.

It does not compare pixels, recognize scientific mechanisms, prove that an asset is semantically appropriate, detect every overlap, or verify actual font availability. The Harness Agent must inspect final PNGs and record `visual_review.status: passed` only after doing so. Generation provenance is an audit record, not cryptographic proof of a tool call; truthful recording remains mandatory.
