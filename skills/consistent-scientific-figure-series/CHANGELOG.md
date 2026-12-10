# Changelog

## v2.0.0 candidate — 2026-12-10

- Status: local second-submission candidate only; no platform submission, no v2 score, no git operation, and no claim that the candidate tag is deployed.
- Baseline: v1 attempt `152500`, **64.75/100**, `scored / partial`, `trace_factor=1`, quota 1/5. The generic feedback had no per-dimension scores, so no hidden rubric weighting is inferred.
- Single variable: checkpoint each figure's editable SVG, SVG-derived PNG, mapping/style, actual invocation log, partial result, and QA before the next image-model call; bind final success to complete artifact/contract QA, one explicit real completed call record per figure, and passed visual review.
- Added `scripts/checkpoint.py` with atomic JSON snapshots and `result.checkpoint` accounting. `model_calls` counts only non-synthetic records explicitly marked `model_call: true`; missing artifacts, synthetic fixtures, or unmarked records cannot finalize as success.
- Added incremental positive and finalization-guard tests. Re-ran all v1 structural and fault-injection tests: 3 figures, 100 positive checks, `model_calls: 0`. Synthetic tests establish file/contract behavior only, not model-generated image quality.
- Retained v1 asset → object → figure mapping, protected text/node/edge semantics, reverse-edge detection, style-token inheritance, editable SVG/PNG requirements, and output-contract checks.
- Rollback: if real Harness execution shows checkpoint overhead threatens the 900-second budget, finalization rejects an otherwise valid real series, or `result.checkpoint` conflicts with a case-specific consumer, return to the unchanged v1 package at the baseline commit above rather than changing style or mapping simultaneously.

## v1.0.0 — 2026-12-09

- Initial research-driven baseline: protected scientific content, reusable asset/object/figure mapping, explicit style tokens, mandatory per-changed-figure image-model use, editable SVG plus PNG, provenance, and dynamic result-contract QA.
- Release commit `0879f77b362ee41437740626076ac3015f8f3cb2`; tag `figure-series-v1.0.0`.
- Local synthetic verification: 3 figures, 100 positive checks, seven artifact/config/contract fault injections plus the synthetic-run guard; zero image-model calls. The official fixed case bundle was unavailable because download required unavailable Vouch credentials.
- Platform attempt `152500`: 64.75/100, `scored / partial`; feedback: `Received and graded in full. Solid — refine for a more complete and rigorous solution.` No per-item feedback was supplied.
