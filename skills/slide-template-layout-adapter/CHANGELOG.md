# Changelog

## v1.2.0 — 2026-12-13 target-theme text normalization

Tag: `slide-template-layout-adapter-v1.2.0`.

- Restarted from the complete v1 text package at commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`; v1 attempt `158524` remains the 71.6667 champion. v2 attempt `159332` scored 63.3333, so its complex-object XML/OPC changes are not carried forward. No official scoring reason is inferred.
- Added the sole v3 variable: direct source font family/size/solid-color normalization for safely identified text placeholders and plain text boxes, driven by the real target layout/master/theme inheritance chain.
- Paragraph/run XML now retains local bold, italic, underline, strike, capitalization, and superscript/subscript baseline. External text links are rebound; internal/unresolved links remain visible text with an explicit exception. Symbol fonts, non-solid fills, and unconfirmed plain-text-box inheritance are disclosed rather than forcibly normalized.
- Added save/reopen semantic signatures and residual direct-format checks. Theme normalization failure is a core failure and removes accepted-looking PPTX candidates.
- Focused synthetic validation: **6/6 passed**, including 13 safe text shapes, one Symbol exception, an unconfirmed-`otherStyle` exception, residual-font rejection, native-aspect regression, and v1 code-invariance checks. Six real LibreOffice PDF pages/six PNGs were generated and all six images opened.
- `map_deck.py` and `render_deck.py` are byte-identical to v1; `clone_related_shape`, `contain`, and `picture_aspect_check` ASTs are unchanged. Current trace `work/traces/v3.jsonl` is CLI-valid **52/52**; shared preflight reports 0 errors. No Git, dry-run, official case, or platform submission was performed.

## v1.1.0 — 2026-12-13 reverted complex-object experiment

- Attempt `159332` scored **63.3333**, versus v1 **71.6667** (−8.3334). The version is retained only as history and is not a v3 code baseline.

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
