# Changelog

## v1.1.0 — 2026-12-13 editable chart preservation

- Baseline: v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`, attempt `158524`, score **71.6667**, no per-dimension summary. No official deduction cause is inferred.
- Added the sole v2 variable: non-placeholder complex-object inventory and relationship-preserving editable chart copies. The existing real layout/master/placeholder mapping is unchanged.
- After save/reopen, encountered charts must remain editable and match source chart XML SHA-256 plus every direct chart relationship target, including embedded workbook bytes. Failures/mismatches are explicit `partial`, never silent text/image substitution.
- Scoped claims honestly: one synthetic column chart was verified; OLE, SmartArt, media, animation, and unencountered variants are not claimed lossless.
- Focused selftest: **5/5 passed**, including positive and negative real six-page PPTX/PDF/PNG, native-ratio failure, and stale-deck cleanup. Trace **52/52 usable**, CLI 0.1.61 valid. Preflight: **0 errors, 18 files, 114590 bytes**.
- No Git, dry-run, platform submission, official three-case run, or score extrapolation.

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
