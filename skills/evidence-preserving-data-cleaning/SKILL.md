---
name: evidence-preserving-data-cleaning
description: "Clean published aggregate-table transcriptions under an explicit data dictionary, per-metric unit/QC rules, and cleaning workorder. Use for auditable sentinel, storage/encoding, unit, duplicate, and QC repair with original-action-result ledgers and reports recomputed from outputs; never infer population statistics or impute missing/invalid source values."
---

# Evidence-preserving data cleaning

Execute the supplied cleaning workorder; do not improvise a scientific cleanup. This Skill is for published aggregate-table transcriptions with explicitly injected storage/encoding faults, **not raw experiments**. It supplies no case answers and does not use hidden provenance.

## Non-negotiable rules

1. Read the real `/input/task.md`, `/input/case.json`, data dictionary, field semantics, per-metric rules, and cleaning workorder before choosing an operation.
2. Never infer population statistics, distributions, physical limits, units, keys, or scientific conclusions from the supplied aggregate values. Never mean/median/mode fill, interpolate, or otherwise replace a missing/invalid source value with an invented value.
3. Preserve true zero. Distinguish source blank, dictionary sentinel, invalid numeric, unknown unit, and QC violation in the ledger.
4. Repair mojibake, headers, values, and units only through explicit mappings. Similar strings are duplicate candidates, not proof of identity. No fuzzy auto-merge.
5. Do not wait for, search for, or depend on `quality-gold.md`. It is not a promised runtime input. Do not use hidden fault provenance as an answer layer.
6. Never overwrite `/input`. Work in `/app/work`; put actual final artifacts in `/app/output`.

## 1. Discover the actual case

Set the installed Skill directory (normally `/skills/weekly-skill`) and run:

```bash
python3 -B "$SKILL_DIR/scripts/discover.py" --input /input --work /app/work
```

Read `/app/work/case_profile.json` and `/input/task.md`. The profile records the original case, nested output-contract location and fields, source hashes, strict decoding result, table headers/samples, and read errors. It treats delimited files only as **candidates**: a dictionary or rule table is not automatically a data source.

If discovery reports missing/unreadable files, preserve that error and plan an honest partial result. Do not invent a replacement source.

## 2. Compile the reviewed workorder

Copy `/app/work/cleaning_plan.template.json` to `/app/work/cleaning_plan.json`, then review every entry against the actual task, dictionary, and cleaning workorder. **Never execute the unreviewed template.**

- Remove dictionary/rule files from `sources`; retain only actual transcription tables. After confirming a source role, remove its `REVIEW_REQUIRED...` marker; the runner rejects unreviewed candidates and placeholder semantics.
- Confirm `case_id`, source roles, header mappings, output columns, and each field's semantic/type.
- Transcribe dictionary sentinels and their meanings exactly. Do not add a sentinel because it looks unusual.
- For each metric, configure its authorized source/target units, exact Decimal factor, aliases, and QC limits. Wide tables normally use one value-field configuration per metric; long tables may use `qc_by_key`.
- Declare real duplicate keys and normalization from the workorder. Use `action: "flag"` unless dropping is authorized. Keep conflicting same-key rows for human review unless the workorder explicitly authorizes another resolution.
- Put only values supported by this run or the explicit workorder in `contract_values`. Do not backfill scientific answers by guessing.

See [references/workorder-schema.md](references/workorder-schema.md) for the executable schema and [references/field-rules.md](references/field-rules.md) for decision rules.

## 3. Execute and checkpoint

```bash
python3 -B "$SKILL_DIR/scripts/clean.py" \
  --input /input --work /app/work --output /app/output \
  --plan /app/work/cleaning_plan.json
```

The runner writes an early partial `result.json`, snapshots and hashes each source under `/app/work/original_snapshot/`, applies only configured transformations, and writes:

- `cleaned/<source>.csv`: cleaned values, with unresolved missing/invalid cells blank rather than imputed;
- `change_ledger.json` and `.csv`: original value, action, result, rule, reason, source row, and review status;
- `row_lineage.csv`: source-row to output-row mapping;
- `manual_review.json`: unknown units, invalid values, QC violations, malformed rows, and duplicate conflicts requiring confirmation;
- `quality_report.json`: counts recomputed by reading the final CSVs and final ledger, not narrative running totals;
- `report.md`, `qa.json`, `run.log`, and `result.json`;
- `delivery_audit.json`: a post-run, record-only inventory of contract resolution and actual artifact existence/SHA-256. It never changes the run result, QA, or process exit status and never repairs data.

The process returns success for a fully executed but scientifically partial run. `partial` is expected when human confirmation or an unresolvable contract field remains; `error` means execution failed. Read the actual files rather than relying on the terminal summary.

## 4. Complete the original output contract honestly

`result.json` always retains `case_id` and adds every top-level field discovered in the original `output_contract`. Common artifact names (cleaned table, quality report, ledger, lineage, review, QA) map to actual run artifacts. This mapping is structural, not a scientific answer. Runner-level exceptions use this same result builder, so a contract field named `status` or `case_id` cannot overwrite the honest error status or case identity with null.

For any other required field, inspect the original contract descriptor and task. If its value can be derived from the actual cleaned table/report or is explicitly requested by the workorder, write that value into `contract_values` and rerun the same command. Otherwise leave it `null`, explain the limitation in `uncertainties`, and keep `status: "partial"`. Do not delete unresolved fields and do not manufacture a value to make QA green.

## 5. Inspect before finishing

- Confirm every contract field exists and all declared artifacts exist. QA must not report a failed structural check. Read `delivery_audit.json` for an independent post-run existence/hash record; its `delivery_complete: false` is evidence to report, not a new execution gate, and it never rewrites `result.json` or QA.
- Reconcile input rows, output rows, malformed-row drops, and duplicate drops. Inspect several ledger cells against the raw snapshot and cleaned CSV.
- Verify that quality-report blank counts and action counts describe the final outputs. A QA pass checks structure and consistency, not the truth of a human scientific judgment.
- Review every `manual_review.json` group. Do not silently resolve an unknown unit, QC breach, malformed row, or conflicting duplicate. Record any genuinely supplied human decision as a new explicit workorder version and rerun.
- Ensure `report.md` states limitations and does not claim population inference, imputation, or a benchmark score.

## Failure handling

Continue other sources when one source fails; preserve its error. Empty tables, absent headers, duplicate mapped headers, malformed rows, unsupported encodings, missing columns, and unknown operations must become visible errors or review items. If the runner fails before execution, inspect `result.json`: known `case_id`, `status: "error"`, errors, structural fields, and every discoverable original contract field must remain present; unknown scientific values stay null and unresolved. `delivery_audit.json` observes missing artifacts without blocking or repairing them. Use a fresh output directory when changing the plan so obsolete artifacts cannot be mistaken for current results. This baseline directly executes CSV/TSV; extract PDF/Office tables with actual available tools and inspect the extraction before cleaning.
