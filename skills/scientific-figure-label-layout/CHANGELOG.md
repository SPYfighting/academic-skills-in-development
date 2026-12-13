# Changelog

## 1.2.0 — scientific-figure-label-layout-v1.2.0 — 2026-12-13

- Changed only deterministic raster execution: added built-in local-font text rendering for nonrotated RGB/RGBA PNG inside explicit user target rectangles. The v1 label contract and v2 SVG render path remain unchanged; three SVG manifests/layouts and the representative rendered SVG bytes matched v2.
- Added optional `font.path` plus font SHA-256 binding, Unicode cmap coverage checks for exact target codepoints, actual glyph-bounds checks, and transparent per-language tiles that clip antialiasing to the target box.
- Preserved PNG dimensions and encoded RGB/RGBA color mode. Independent decoded-pixel comparison requires zero changes outside target boxes; mode conversion now fails.
- Added an explicit JPEG refusal policy: ordinary lossy re-encoding cannot establish unchanged non-target pixels, so neither rendering nor audit claims a JPEG pixel lock.
- Added pinned `Pillow==9.2.0` in `requirements-raster.txt`; SVG remains standard-library-only. Missing Pillow/font/file/glyph, unsupported mode/rotation, and missing official visual transcription fail honestly.
- Focused synthetic regression: 13/13 tests passed. RGB compared 263,800 outside-target pixels with 0 changes; RGBA compared 199,000 with 0 changes; an injected outside-target change detected exactly 1 pixel. Repeat rendering was byte-identical. Both positive images were opened for visual inspection. No official v3 effect or score is claimed.
- v2 attempt `159322` is the official 97/100 champion baseline; v1 attempt `158510` scored 96/100. v3 was not submitted and no Git operation was performed in this round.

## 1.1.0 — scientific-figure-label-layout-v1.1.0 — 2026-12-13

- Changed only the execution strategy from generative whole-image editing to canvas-locked local text rendering; retained the v1 per-label ID/target/language contract and layout unchanged.
- Added deterministic in-place SVG target-text replacement and independent source/final canvas-attribute and full non-target DOM comparison.
- Added standard-library decoded PNG auditing that rejects any changed pixel outside declared target regions and rejects canvas resizing; unsupported formats fail closed.
- Added rejection of whole-canvas wrappers and final generative-image provenance. Model assistance is restricted to unavoidable local target-background repair followed by deterministic compositing.
- Added `canvas_audit.json` and `canvas_locked` to QA/result while preserving complete failed outputs for missing/external images.
- Focused synthetic regression: 15/15 tests passed, including v1/v2 contract parity, English/bilingual/symbol positives, non-target and canvas negatives, PNG pixel positives/negatives, and exception results. No official-effect claim.

## G04 first-review fixes — 2026-12-13

- Initialized SVG extraction state and removed unsafe `relative_to` assumptions so missing/external images always produce complete failed QA and result files.
- Preserved explicit target newlines through mock rendering and SVG extraction, with `explicit` versus `soft` break metadata and positive/typo regression cases.
- Added exact actual-SVG non-target text auditing for omitted, changed, missing, unknown, and extra text without misclassifying target labels.
- Expanded and reran the local regression suite: 22/22 passed; retained the real Harness non-target failure outside the submission package.

## 1.0.0 — scientific-figure-label-layout-v1.0.0

- Added input-given label ID / exact target / language binding.
- Added post-render character, language, missing-label, and qualifier checks.
- Added a gate-off v0 control using the same renderer and layout for single-variable tests.
- Added standard-library text measurement, exact wrapping, overflow/overlap checks, and non-target review contracts.
- Added real Harness image-tool provenance and hash-bound visual transcription requirements.
- Added dynamic `result.json`, dual installation paths, empty-directory smoke, and package audit.
- Added synthetic English, bilingual, and scientific-symbol examples.
- Real tool validation identified an added duplicate watermark; no official score or hidden-case success is claimed.
