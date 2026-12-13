# Submission: slide-template-layout-adapter v1.3.0

## 好任务

Template adaptation can damage a scientific deck when text and figures are moved into target placeholder geometry indiscriminately. This version addresses the narrower problem of obtaining real target layout/master/theme inheritance while keeping the source's existing coordinates, dimensions, stacking order, objects, direct formatting, scientific values, tables, images, and notes intact.

## 好作品

The runtime reads the actual case and two real PPTX files, inventories every target master/layout/placeholder, and writes a page-by-page map. The v4 adapter keeps the source canvas and copies each source object in original z-order without scaling or text fitting. Compatible placeholders map one-to-one to real target `idx/type`; resolved source geometry is materialized before target inheritance is attached. Unconfirmed mappings remain editable local shapes with explicit exceptions. Target layout/master backgrounds apply, while direct source font/color formatting is not cleared.

Save/reopen QA requires exact recursive source geometry at 0 EMU tolerance, exact top-level z-order, full target layout/master/theme chains, source paragraph/table/numeric-token preservation, exact notes, and identical image hashes. The champion's native/display image aspect-ratio check and stale-output cleanup remain. LibreOffice produces actual PDF/PNG previews. Dynamic result assembly preserves all runtime `output_contract` fields and propagates adaptation limitations.

Both `/skills/weekly-skill` and `/app/submission` are supported. The only preflight entry is `scripts/preflight.py --smoke`. Synthetic source-deck and target-template generators are included as code, not binary answers. Version: `slide-template-layout-adapter-v1.3.0`.

## 好效果

Local validation uses only authorized synthetic fixtures and makes no official-case, baseline-Agent, score, or scientific claim. Final `work/run_selftest_v4.py` result: **6/6 tests passed**. The six-slide fixture contains editable text, a 3×3 table, a native PNG, direct Arial/red formatting, and distinct notes. It produced a reopened editable PPTX, a real six-page PDF, and six nonblank 1080×810 PNGs using LibreOffice 26.2.4.2; all six adapted previews were opened and checked.

The checks confirmed exact geometry/z-order, real target theme chains, table values, numbers, notes, image SHA-256, direct formatting, explicit unconfirmed-placeholder exceptions, and failure cleanup after injected geometry/content mutations. Page 3's long-title clipping is also present in the separately rendered source and is intentionally not hidden by reflow. Exact artifact sizes, hashes, visual observations, trace validation, and package audit are recorded in `work/v4-验证记录.md`.

Known boundaries include source visual defects, complex OLE/SmartArt/animation relationships, renderer/font differences, and the need for human visual and scientific review. Missing renderers produce honest `partial`; failed core/content/geometry/inheritance checks produce `failed`.
