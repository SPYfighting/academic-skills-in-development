# Changelog

## v3.0.0 candidate — 2026-12-10

- Status: local third-submission candidate only; no platform submission, dry-run, git operation, deployed-tag claim, or v3 score.
- Baseline and rollback: copied from v1 `outputs/submission/`, attempt `152500`, **64.75/100**, release commit `0879f77b362ee41437740626076ac3015f8f3cb2`, tag `figure-series-v1.0.0`.
- v2 archive: attempt `153161` scored **64.0/100**, delta **−0.75**. Its checkpoint/finalization hypothesis did not convert into an observed gain. v3 contains no `checkpoint.py`, `result.checkpoint`, or v2 completion gate.
- Single variable: for an existing annotated editable SVG, use that source as semantic/geometric authority and apply source-preserving style-only edits; the image-model draft is visual reference rather than redraw authority. Add/replace without editable SVG keep their v1 operation-specific authorities and reconstruction.
- Added `scripts/source_svg_style.py`: applies configured presentation tokens to existing SVG elements and audits that text, nodes, edges, XML IDs, geometry, and non-style attributes are unchanged. Non-allowlisted inline-style changes such as `display:none` fail.
- Preserved mandatory real per-changed-figure model invocation and v1 provenance/result behavior. No model calls were made during local candidate preparation; real model behavior is unverified.
- Verification: reran all v1 100 positive checks and eight original fault-injection/guard cases. Added a source-style positive test, unchanged-v1-QA compatibility test, and six source-tamper negative tests. See `SUBMISSION.md` and the external validation record for exact evidence.

## v2.0.0 archived — 2026-12-10

- Attempt `153161`, release commit `b7719dffd52a547c599db043f69abea86207659f`, tag `figure-series-v2.0.0`: **64.0/100**, **−0.75** versus v1.
- Tested per-figure atomic checkpoints and a complete-real-artifact/model-call/visual-review finalization gate. Local structural tests passed, but the platform result did not improve. Archived; not the parent of v3.

## v1.0.0 champion — 2026-12-09

- Initial research-driven baseline: protected scientific content, reusable asset/object/figure mapping, explicit style tokens, mandatory per-changed-figure image-model use, editable SVG plus PNG, provenance, and dynamic result-contract QA.
- Release commit `0879f77b362ee41437740626076ac3015f8f3cb2`; tag `figure-series-v1.0.0`.
- Local synthetic verification: 3 figures, 100 positive checks, seven artifact/config/contract fault injections plus the synthetic-run guard; zero image-model calls.
- Platform attempt `152500`: **64.75/100**, `scored / partial`, `trace_factor=1`; current champion and rollback baseline. Harbor supplied no per-dimension breakdown.
