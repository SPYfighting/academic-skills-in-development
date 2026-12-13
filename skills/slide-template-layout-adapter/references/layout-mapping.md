# Layout mapping and overrides

## Real inventory

`map_deck.py` enumerates **all** masters and their layouts. A layout is identified by global `index`, `name`, `layout_partname`, and `master_partname`; each placeholder by actual `idx`, `type`, name, and geometry. The source manifest records each page's paragraphs, numeric/unit tokens, image hashes, and exact notes. No scientific interpretation is generated.

## Automatic choice

The mapper scores real layouts by cover/section/content/closing role and required title/body/subtitle/picture slots. This is a deterministic layout heuristic, not narrative optimization. Every page receives a map, including the last. An empty source title or body is not invented.

Each slot contains:

```json
{
  "content_role": "body",
  "source_shape_ids": [3, 4],
  "target_idx": 2,
  "target_type": "BODY",
  "mode": "placeholder",
  "fallback_reason": null
}
```

When no compatible slot exists, `target_idx` and `target_type` are `null`, `mode` is `editable_fallback`, and the reason is mandatory. The adapter later records the actual shape id and never labels it a placeholder.

## Reviewed override input

An optional override file can replace only the target layout and slot idx for selected pages:

```json
{
  "pages": [
    {
      "page_number": 2,
      "target_layout_index": 1,
      "slots": {"title": {"target_idx": 0}, "body": {"target_idx": 1}}
    }
  ]
}
```

Indices refer to the generated `template_inventory.json`. A nonexistent layout, nonexistent placeholder, or incompatible type is an error. Do not rename a free shape to fake a type. Map hashes bind it to exact source/template files; stale maps are rejected.

## Inheritance and local exceptions

Placeholders retain layout geometry, theme font family/color, and other inherited properties unless a recorded exception is necessary. v1.2.0 copies paragraph/run XML to preserve bold, italic, underline, strike, capitalization, and superscript/subscript baseline, then clears source direct `latin/ea/cs`, `sz`, and `solidFill`. Real placeholders inherit through their mapped target layout/master. Plain fallback or auxiliary text boxes use master `otherStyle` plus theme only when both are structurally confirmed; otherwise source direct formatting remains with a `target_text_inheritance_unconfirmed` exception.

Symbol typefaces and non-solid/no-fill text formatting are preserved as explicit local exceptions because their meaning is not safely reducible to a theme color/font. External text hyperlinks are rebound; internal/unresolved link relationships are not guessed and remain visible text with an exception. Exceptions are listed per page/shape in `adaptation_map.json` and aggregated in `adaptation_report.json`; they do not claim absolute visual uniformity.

Local font size is applied only after estimated overflow: title/subtitle 30→18 pt and body 20→14 pt. At minimum size, unresolved overflow is a warning and `partial`, never deletion or hidden text. Auxiliary objects remain editable local objects when v1's relationship-preserving copy is possible.

Pictures are contained with original aspect ratio and no forced scientific-content crop. A picture fallback reserves a non-overlapping local region. This is object placement, not chart redrawing.

## Verification and limitations

After saving, the adapter checks ZIP integrity, duplicate part names, reopen success, page count, exact layout/master part names, actual placeholder idx/type, paragraph and numeric-token multisets, exact notes, source image hashes, shape bounds, source/target local-semantic signatures, and residual direct font/color/size. Allowed fit sizes and disclosed symbol/non-solid-fill exceptions are distinguished from normalization failures. These checks do not prove semantic mapping choices, visual aesthetics, renderer-specific effective fonts, or scientific validity. Complex chart/OLE/SmartArt/animation parts can require manual repair; any relationship-copy error is explicit.
