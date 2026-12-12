# Changelog

## v1.0.2 — 2026-12-12

- Added chart evidence validation for page, figure, panel and task/caption/input-index references; invalid evidence forces partial.
- Added `required_result_fields` contract alias expansion without wrapper placeholders.
- Added stable unique keys for duplicate table ids and separate CSV exports.
- Added indexed error handling for non-object chart/table entries while retaining valid items and writing partial results.
- Added image verification for error-bar endpoints, color and line segments; unverified bars report no deterministic error value.
- Added image verification for microscopy scale bars and target objects; unverified measurements report no real length.
- Expanded synthetic self-test to 70 checks; independent t92 suite now passes 19/19.

## v1.0.1 — 2026-12-12

- Disclosed ambiguous same-color columns with candidate segments and forced partial results.
- Made `not_detected` bars fail QA instead of passing on list presence.
- Required every discovered table to be declared and parsed.
- Enforced input-root resolution, regular-file and no-symlink source checks.
- Restricted table ids to safe names and blocked output traversal.
- Made case.json/profile authoritative for case_id.
- Added stable panel-qualified keys for duplicate chart ids.
- Added `fields` / `required_fields` / `result_fields` contract alias expansion.
- Added stable partial results for malformed JSON/UTF-8 plans while preserving real tables.
- Rejected calibration pixels outside the source image.
- Expanded synthetic self-test to 51 checks; independent t24 suite now passes 12/12.

## v1.0.0 — 2026-12-12

- Added evidence-first Agent workflow and deterministic chart tools.
- Added linear/log XY calibration, color trace extraction, bar extraction and scale-bar conversion.
- Added CSV/TSV/JSON/Markdown table parsing.
- Added SVG/PNG overlays, evidence records, QA and `result.json` contract backfill.
- Added explicit partial-result handling for missing plans, sources, calibration, units and unsupported formats.
- Added synthetic self-test harness outside the submission package.
- No official submission or score yet.
