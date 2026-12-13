# Changelog

## 1.2.0 — v3 evidence coverage and calibration (local only)

- Branched directly from the v1.0.0 champion package at commit `e145c63`; did not carry forward the v1.1.0 delivery/exception changes.
- Added criterion-responsive direct-evidence instructions and script-derived input locators.
- Counted only supported `met`/`not_met` decisions as evidence coverage; quotes on `uncertain` criteria no longer inflate coverage.
- Calibrated output confidence by hard-criterion evidence coverage so high self-reported confidence cannot compensate for missing evidence.
- Required direct hard-criterion mismatch evidence for exclusion and preserved missing-full-text uncertainty.
- Kept record conservation, bibliographic payloads, duplicate/version grouping, score formula structure, output record fields, and deterministic tie breakers from v1.
- Planned immutable tag: `literature-screening-ranking-v1.2.0`. No Git operation, platform submission, or official v3 score has been performed.

## 1.1.0 — v2 final feedback (not the v3 base)

- Attempt `157285` finished at **65.6667/100**, `scoreIsFinal=true`, versus **67/100** for v1 attempt `156824` (delta **−1.3333**).
- v1 remains the champion; v3 therefore branches from v1 rather than v2.

## 1.0.0 — v1 champion baseline

- Added evidence-bound assessment validation.
- Added full-record conservation and partial-status reporting.
- Added exact-DOI duplicate groups and possible-version review flags.
- Added deterministic scoring, tie groups, ranking, and optional top-k.
- Added output-contract field preservation and JSON/CSV/QA exports.
- Added synthetic self-test coverage. Official attempt `156824` later finished at **67/100**, `scoreIsFinal=true`; this is the current champion.
