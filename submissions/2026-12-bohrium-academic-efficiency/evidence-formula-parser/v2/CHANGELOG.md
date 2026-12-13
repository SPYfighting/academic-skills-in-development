# Changelog

## v1.0.4 — 2026-12-13

- Branched locally from champion attempt 156936 (63.6667 final), commit `58ea84cf7dd5adbabde6cfc1c638b4053287f05d`, tag `formula-parser-v1.0.3`; no Git or platform action was performed in this iteration.
- Added one executable recomputation witness per numeric check with original values/units, SI conversion, explicit substitution, real calculation steps, result/null, dimensions, error, tolerance and pass status.
- Added optional `formula_id` backlinks and formula-level `not_recomputed` / `symbolic_only` / `insufficient_data` reasons; unknown links force partial.
- Added explicit unable witnesses for division by zero, real-domain errors, missing inputs and dimensional inconsistencies. Witnesses never claim experimental validation.
- Preserved MathML, variable, derivation, evidence, restricted-AST, unit, tolerance and contract algorithms. Champion 64/64 regression plus 33/33 new synthetic checks passed (97/97 total).
- Updated `GITHUB_URL.txt` to planned immutable tag `formula-parser-v1.0.4`; publication and anonymous HTTP verification remain pending an authorized release step.

## v1.0.3 — 2026-12-12

- Official attempt 156828 was rejected before sandbox evaluation because `.xml` is an unsupported Skill resource type; no quota was consumed.
- Renamed the synthetic MathML example to `source-formulas.mathml.txt` and updated all references.

## v1.0.2 — 2026-12-12

- Added evidence resolution against the input manifest, XML ids and source-text locators; fabricated or missing locations force partial.
- Added `required_result_fields` contract alias expansion without wrapper placeholders.
- Made `expected_unit` mandatory; missing units now produce unable/error/partial instead of borrowing the actual unit.
- Detected duplicate formula semantics ids, retained the first entry and recorded error/uncertainty/partial.
- Expanded synthetic self-test to 64 checks; independent t90 suite now passes 17/17.

## v1.0.1 — 2026-12-12

- Isolated unsupported MathML failures per formula node while retaining source structure and warnings.
- Added stable conflict keys for duplicate formula source IDs and derivation step IDs.
- Made case.json/profile the authoritative case_id source.
- Validated variable required fields, evidence and empty-range annotations; diagnosed duplicate symbols.
- Added `fields` / `required_fields` / `result_fields` contract alias expansion without wrapper placeholders.
- Rejected invalid tolerance types and added stable partial results for malformed JSON/UTF-8 plans.
- Expanded synthetic self-test to 52 checks; independent t25 suite now passes 13/13.

## v1.0.0 — 2026-12-12

- Added XML/MathML-first formula discovery and structure-preserving LaTeX conversion.
- Added source-ID and file-path evidence binding.
- Added Agent plan schema for variables, derivations, numeric checks and claims.
- Added restricted AST evaluation, SI conversion, dimensional checks and intermediate-value traces.
- Added `result.json` contract backfill, QA and honest partial-result handling.
- Added synthetic self-test harness outside the submission package.
- No official submission or score yet.
