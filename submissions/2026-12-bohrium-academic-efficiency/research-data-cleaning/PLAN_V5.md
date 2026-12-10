# PLAN v5 — field-level issue inventory and non-blocking consistency self-check

Baseline: v4 (`research-cleaning-v4.0.0`, attempt 153814 = 72.0/100).

## Gap

`quality_report.json` carries per-field counters (`output_blank`,
`blank_fraction`, `events_by_action`) but not the field-level issue inventory the
task statement asks for: missing rates, anomaly counts, duplicate groups and
conversion records per field, with affected scope. Duplicate information exists
only as one source-level integer. The existing QA recomputation checks row and
blank totals and, because it sits inside `run_qa`, a failure there can flip the
run to `partial`.

## Single variable

`Cleaner.compute_quality` gains three additive blocks:

- `issue_summary` per field, with four categories (`missing`, `anomaly`,
  `format_conversion`, `duplicate_key_participation`) always present and
  zero-filled when empty, each carrying `event_count`, `cell_count`,
  `affected_rows`, `event_ids`, `actions`, `reasons`, `rules`, `review_codes`.
- `duplicate_groups` per source with `key_fields`, `key`, `rows`, `kept`,
  `dropped`, `conflict`, `event_ids`.
- `consistency` at top level: `status`, `blocking: false`, `warnings`, `checks`.

## The two counting traps this must avoid

`clean_numeric` and `clean_string` join several actions with `+`, so a composite
action must be split before classification. `unit_converted` is recorded once on
the unit column and once on the value column, and `unit_cleared_with_value` is
emitted per missing value as a consequence event. Summing raw counters would
report four missing cells as eight events and one conversion as three. Both are
handled by splitting actions and marking consequence events as non-counting,
with `event_count` and `cell_count` reported separately.

## Unchanged

`run_qa`, `execute`, `main` exit codes and status logic; `schema_version`;
`cleaned/*`, `change_ledger`, `row_lineage`, `manual_review`, `result.json`,
`qa.json`, `report.md`. The self-check only appends warnings and is wrapped so
that an exception cannot fail the run.

## Rollback

Any change beyond `quality_report.json` and `delivery_audit.json`, any status or
exit-code change, any imputed source value, or any non-deterministic output blocks
submission. If the platform score is ≤ 72.0, v4 stays champion.
