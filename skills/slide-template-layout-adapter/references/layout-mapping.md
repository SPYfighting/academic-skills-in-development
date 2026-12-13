# Layout mapping, source geometry, and exceptions

## Real inventory

`map_deck.py` enumerates **all** target masters and layouts. A layout is identified by global `index`, `name`, `layout_partname`, and `master_partname`; each placeholder by actual `idx`, `type`, name, and geometry. The source manifest records each page's paragraphs, table text, numeric/unit tokens, image hashes, and exact notes. No scientific interpretation is generated.

## Automatic page choice

The champion mapper scores real layouts by cover/section/content/closing role and required title/body/subtitle/picture slots. This deterministic heuristic is unchanged in v4. Every page receives a real target layout map, including the last. The adapter additionally verifies the mapped layout/master/theme part identities after save/reopen.

An optional reviewed override can replace only target layout and slot indices for selected pages. Indices refer to `template_inventory.json`; nonexistent layouts/placeholders and incompatible types are errors. Map SHA-256 values bind it to exact source/template files.

## v4 adaptation is not slot-content reflow

The v1 map's semantic slots remain review metadata, but v4 does **not** merge multiple source objects into a target placeholder. Instead it deep-copies every source object in original order and preserves its exact EMU `left/top/width/height`. The output uses the source slide canvas; target page dimensions never trigger object scaling.

- Non-placeholder text, tables, pictures, and supported related objects remain local editable objects with their source geometry and formatting.
- A source placeholder maps only to an unused compatible target placeholder. Exact types match; title/center-title and body/object/text families are treated as compatible. Same `idx` is preferred, then a compatible unused target slot.
- Before target inheritance is attached, resolved source placeholder geometry is materialized as local `xfrm`. Thus the object does not jump to target layout coordinates.
- Direct run/paragraph formatting is retained. Target theme font/color appears only where the source does not override it.
- New blank slides inherit target layout/master background. Source slide background definitions are not copied.

## Unconfirmed placeholder exception

If no compatible one-to-one target placeholder exists, v4 removes only the source placeholder marker, preserves the object and its geometry/content/direct formatting, and records:

```json
{
  "kind": "placeholder_mapping_unconfirmed",
  "resolution": "source geometry/content retained as editable local shape; no fake placeholder claimed"
}
```

The page remains technically usable but adaptation status/template compliance is `partial` with a warning. This is the required uncertain-mapping fallback; it is not silent success and not a fabricated placeholder.

## Verification and limitations

After saving, the adapter checks ZIP integrity, duplicate part names, reopen success, page count, exact layout/master/theme part names, actual placeholder idx/type, recursive source geometry at **0 EMU tolerance**, top-level shape-ID z-order, paragraph/table and numeric-token multisets, exact notes, source image hashes, shape bounds, and native/display picture aspect ratio. Geometry/content/z-order failures are core failures and remove the accepted deck.

These checks do not prove aesthetic quality or scientific validity. Existing source overflow/overlap remains by design and must be visually disclosed. Complex chart/OLE/SmartArt/animation parts retain the champion's relationship-copy boundary; failures are explicit. LibreOffice output can differ from Microsoft PowerPoint.
