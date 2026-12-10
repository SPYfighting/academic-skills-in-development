# VALIDATION v5

Environment: WSL2 Ubuntu 24.04, Python 3.12.3 (system interpreter; the task
directory has no usable virtualenv). Synthetic `examples/minimal_case` plus
constructed composite-action and failure cases. No official fixed case was run.

## Counts that matter

| Quantity | Result |
|---|---|
| Missing cells in `value` | 4 events / 4 cells, rows [4,5,7,8] |
| Same absences on `unit` | 4 `consequence` events, not added to the main count |
| One composite conversion | 1 event / 1 cell in `format_conversion`, 2 further consequence events |
| Duplicate groups | 2, matching `duplicate_groups_in_ledger`; one group `conflict=true`, one `dropped` |
| Consistency checks | 8/8 pass, `warnings=[]`, `blocking=false` |

`blank_fraction` keeps its old meaning (0.4 on `value`) and is explicitly flagged
as not being a missingness rate; original reasons such as `not_detected` are kept
inside `issue_summary.missing.reasons`.

## Fail-open behaviour

Changing `value.output_blank` from 4 to 3 turns `consistency` into `warning` while
`blocking` stays false. Monkeypatching the self-check to raise leaves the run
`partial` and still delivers. An unknown action lands in `uncategorized` with a
warning instead of failing.

## Tests

- Inherited: 8/8 (`test_pipeline` 3, `test_delivery_audit` 2,
  `test_early_failure_contract` 3). Two byte-identity whitelists were widened to
  permit `quality_report.json` (and `delivery_audit.json`, which embeds its hash);
  no other assertion was changed.
- New `tests/test_field_issues.py`: 9/9 — zero-filled categories, composite
  action, non-doubled consequences, affected-row agreement, tamper detection,
  exception downgrade, unknown action, byte-identical repeat runs, and no
  imputation (S-02/S-05/S-06 still blank, no impute action, policy unchanged).
- `validate_submission.py`: `status=ok`, 27 files, no errors.

## Byte-level comparison

Nine of eleven runtime artefacts are byte-identical to v4: `cleaned/*`,
`change_ledger.json/csv`, `row_lineage.csv`, `manual_review.json`, `result.json`,
`qa.json`, `report.md`, `run.log`. Only `quality_report.json` and
`delivery_audit.json` differ.

## Not verified

No platform run, no official cases. `header_map` column attribution and the
`conflicts=drop` duplicate path are covered by code reasoning and synthetic cases,
not by real data.
