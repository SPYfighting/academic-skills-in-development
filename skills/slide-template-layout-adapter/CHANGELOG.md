# Changelog

## v1.3.0 — 2026-12-13 source-geometry-first adaptation

Tag: `slide-template-layout-adapter-v1.3.0`.

- Rebranched from champion v1 (`attempt 158524 = 71.6667`); v2 complex-object changes and v3 direct font/color clearing are not inherited. The initial copy had 18/18 byte-identical files.
- Replaced only the adaptation execution path: preserve the source canvas and every object's exact EMU geometry, z-order, content, and direct formatting while attaching real target layout/master/theme/background inheritance.
- Added one-to-one compatible placeholder confirmation. Source placeholder geometry is materialized before target inheritance; unconfirmed mappings remain editable local shapes with explicit exceptions.
- Added save/reopen recursive geometry checks at 0 EMU tolerance and top-level z-order checks. Kept champion content/notes/image-hash, native-aspect, cleanup, mapping, renderer, and dynamic-contract algorithms.
- Expanded the synthetic six-page fixture with a real 3×3 table, a native picture, editable text, direct formatting, and notes. Focused validation: **6/6 passed**, all six adapted previews visually opened. Source page 3 title clipping is preserved and disclosed rather than repaired by reflow.
- No Git operation, dry-run, platform submission, official-case claim, or new score is asserted.

## v1.0.0 — 2026-12-13 first-round verification fixes

- Added the second-round repeated-output-directory fix: stale final/candidate PPTX files are deleted before adaptation and after exceptions/core failure, while source/template and parent versions remain untouched. The wrong-idx/type regression now preseeds stale files and verifies that failed-result `outputs` excludes `presentation.pptx`.
- Fixed placeholder and editable-fallback image containment to use original native pixel width/height. Fallback `add_picture` no longer receives forced width/height before fitting.
- Added save/reopen native-pixel versus displayed aspect-ratio QA: zero crop and at most 1% relative error; intentional 25% distortion is a core failure.
- Aggregated every `adaptation_report.json` limitation into result `limitations` and `uncertainties` while retaining core/render/dynamic-field state layering.
- Re-ran **11/11** local synthetic tests and real PPTX/PDF/PNG rendering; opened all 12 positive/fallback previews. Regenerated trace: **138/138 usable events**, CLI-valid, all `reused:false`.
- Final shared preflight: **0 errors, 18 files, 105858 bytes**. No Git operation, official-case claim, dry-run, or platform submission was added.

## v1.0.0 — 2026-12-12

Tag: `slide-template-layout-adapter-v1.0.0`.

- First implementation of the single planned variable: real whole-deck slide→layout→master and placeholder idx/type mapping, relative to a minimal safe source-copy baseline.
- Added actual input discovery, complete master/layout inventory, reviewed override support, exact source content/notes/image preservation checks, and editable missing-placeholder fallbacks.
- Added bounded overflow handling, aspect-ratio-preserving picture placement, per-page change/version records, save/reopen structural verification, and full-deck real PDF/PNG rendering.
- Added dynamic output-contract assembly with honest `success`/`partial`/`failed` states and core/render failure separation.
- Added one dependency-free preflight smoke, both installation paths, synthetic source/template generators, MIT license, and fixed-source NOTICE.

No official case, baseline comparison, platform score, GitHub publication, or platform submission is asserted by this entry.
