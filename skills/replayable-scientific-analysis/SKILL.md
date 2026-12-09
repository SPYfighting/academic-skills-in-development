---
name: replayable-scientific-analysis
description: "Execute multi-step scientific data analysis from real CSV/TSV/JSON/SQLite inputs with explicit cleaning rules, statistical checks, figures, reports, output-contract backfill, and replayable evidence. Use for research tasks that require auditable numbers and honest partial results, not for decorative figures or prewritten answers."
---

# Replayable scientific analysis

Turn a raw research table or SQLite database into a result that another person can recompute. The skill coordinates discovery, cleaning, analysis, visualization, reporting, and contract backfill. It does not supply case answers.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, and every referenced source before choosing a method.
- Work in `/app/work`; final artifacts and `result.json` go in `/app/output`.
- Preserve the original `case_id` and every field named by the original `output_contract`.
- Save an honest partial `result.json` early, then replace it only with results produced by the current run.
- Use actual installed tools. Record missing packages, failed queries, unreadable files, and unresolved scientific choices.

## Workflow

### 1. Discover the real case

```bash
python3 -B scripts/discover.py --input /input --work /app/work
```

Read `/app/work/case_profile.json`, `/app/work/analysis_plan.template.json`, and `/input/task.md`. The profile contains file hashes, table schemas, samples, null/duplicate diagnostics, the raw output contract, and a source inventory. The generated template also includes detected numeric/categorical columns, contract paths, and suggested task requirements for review. If a source is absent or unreadable, keep that fact in the profile and plan a partial result.

### 2. Write the analysis plan

Compile the task and data dictionary into a conservative, evidence-mapped draft:

```bash
python3 -B scripts/compile_task.py --input /input --work /app/work
```

Read `/app/work/requirements.json`, `/app/work/data_dictionary.json`, `/app/work/field_mapping.json`, and `/app/work/analysis_plan.draft.json`. Copy the draft to `/app/work/analysis_plan.json` and confirm every suggested source, endpoint, cleaning rule, analysis, figure, answer, and contract mapping. The draft is review-required and may be wrong; the task and data remain authoritative. The plan is the executable specification: source paths, cleaning operations, analyses, figures, report content, advisory requirement evidence, and contract-field values.

Read [references/plan-schema.md](references/plan-schema.md) for the full schema. Use [references/statistics-guide.md](references/statistics-guide.md) when choosing a test or model. Do not infer a grouping variable, endpoint, unit, exclusion rule, or causal claim from a dataset name.

Minimum plan shape:

```json
{
  "case_id": "copy-from-case.json",
  "title": "Short task-specific title",
  "sources": [{"id": "main", "path": "data.csv", "type": "csv"}],
  "cleaning": {
    "main": [
      {"op": "drop_duplicates", "subset": ["id"], "keep": "first"},
      {"op": "to_numeric", "columns": ["measurement"], "errors": "coerce"},
      {"op": "flag_outliers", "columns": ["measurement"], "method": "iqr", "threshold": 1.5}
    ]
  },
  "analyses": [
    {"id": "describe", "type": "descriptive", "dataset": "main", "columns": ["measurement"]},
    {"id": "compare", "type": "group_compare", "dataset": "main", "numeric": "measurement", "group": "condition", "test": "auto"}
  ],
  "figures": [
    {"id": "groups", "type": "box", "dataset": "main", "x": "condition", "y": "measurement", "title": "Measurement by condition"}
  ],
  "report": {"title": "Analysis report", "summary": "Task-specific context", "conclusions": []},
  "contract_values": {},
  "artifacts": {}
}
```

### 3. Preflight the plan

```bash
python3 -B scripts/planlint.py --input /input --work /app/work --plan /app/work/analysis_plan.json
```

Fix reported source, column, analysis, figure, and contract-reference errors before execution. Requirement evidence that can only resolve after execution is reported as a warning, not a failure.

### 4. Execute and checkpoint

```bash
python3 -B scripts/run.py --input /input --work /app/work --output /app/output \
  --plan /app/work/analysis_plan.json
```

The runner snapshots sources, applies each cleaning operation with row/cell counts, writes cleaned CSVs and a change ledger, runs analyses, renders PNG+SVG figures from the same data, writes an answer-first Markdown report, materializes contract-specified output paths, and updates `result.json` after every stage. It never deletes an input.

Use the plan's `contract_values` for computed answers and `artifacts` for contract fields that expect a path. Common contract aliases are filled automatically when their names clearly indicate cleaned data, statistics, figures, reports, sources, quality, or changes. Top-level contract keys remain authoritative. If a required top-level field cannot be filled, leave it `null` and add a specific `pending_human` or `uncertainty` entry; the runner will mark the result partial.

### 5. Run the bounded repair loop

```bash
python3 -B scripts/repair_loop.py --input /input --work /app/work --output /app/output \
  --plan /app/work/analysis_plan.json --max-iterations 2
```

If `repair_required.json` reports errors, fix the plan and rerun the same command. The loop preserves each iteration in `repair_state.json` and stops after two attempts.

Read `/app/output/qa.json`. Validation checks input hashes, top-level contract completion, artifact existence, row-count reconciliation, answer presence, and recomputation of descriptive, group-comparison, correlation, regression, and SQL results. Nested leaf gaps and unresolved requirement evidence are advisory warnings; required top-level outputs and real run errors still determine partial status. A passing structural check does not prove scientific correctness; inspect the actual tables, figures, and report before finishing.

## Statistical guardrails

- Match the test to the design: independent vs paired data, number of groups, outcome type, and multiplicity.
- Report sample sizes, effect sizes, confidence intervals, assumptions, and the exact method.
- Use non-parametric or robust alternatives when assumptions fail; explain the choice.
- Treat outliers as flags unless the task authorizes exclusion. Record every exclusion.
- Do not claim causation, generality, or significance beyond the design and data.
- For SQL, open databases read-only, qualify table/column names, record the exact query, and check join cardinality.

## Deliverables

| File | Purpose |
|---|---|
| `result.json` | `case_id`, status, original contract fields, sources, analyses, artifacts, errors, uncertainties, changes, QA |
| `cleaned/*.csv` | Actual analysis tables after recorded transformations |
| `cleaning_ledger.json` | Every operation with before/after counts and affected rows |
| `analysis/*.json` and `*.csv` | Machine-readable statistical results and tables |
| `figures/*.png` and `*.svg` | Data-driven figures with editable vector counterparts |
| `report.md` | Reader-facing methods, results, figures, and limitations |
| `qa.json` | Independent structural and numerical checks |
| `run.log` | Actual stage commands, versions, statuses, and failures |

## Failure and recovery

- A failed source does not invalidate other sources. Continue with defensible stages and mark the result partial.
- A failed analysis does not erase cleaned data or earlier results. Keep the error in `result.json` and `run.log`.
- If a contract field is ambiguous, inspect the raw contract and task together; record the interpretation in `uncertainties`.
- Re-run from the saved plan after fixing a source mapping or method. Do not hand-edit computed numbers to satisfy a contract.
