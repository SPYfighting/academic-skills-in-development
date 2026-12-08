# Analysis plan schema

`analysis_plan.json` is authored by the running Agent from the real task. Paths are relative to `/input`. The runner rejects a `case_id` that differs from `case.json`.

## Top level

| Field | Type | Meaning |
|---|---|---|
| `case_id` | string | Exact case identifier |
| `title` | string | Task-specific analysis title |
| `sources` | list | Data sources to load |
| `cleaning` | object | Cleaning steps keyed by source id |
| `joins` | list | Optional cleaned-dataset joins with cardinality evidence |
| `requirements` | list | Task requirements bound to analysis ids or artifact paths |
| `analyses` | list | Statistical or query outputs |
| `figures` | list | Figures generated from cleaned data or analysis tables |
| `report` | object | Report title, context, conclusions, limitations |
| `contract_values` | object | Computed values for original output-contract fields |
| `artifacts` | object | Output paths for original output-contract fields |
| `uncertainties` | list | Interpretations or limits that remain |
| `pending_human` | list | Decisions requiring confirmation |

## Sources

```json
{"id": "main", "path": "data.csv", "type": "csv", "encoding": "utf-8-sig", "delimiter": ","}
```

Supported types: `csv`, `tsv`, `json`, `sqlite`. For SQLite add `"table": "measurements"` or `"query": "SELECT ..."`; queries run read-only. Use stable ids because cleaning, analyses, and figures refer to them.

## Cleaning operations

Each operation records rows/cells before and after. Supported operations:

- `rename`: `mapping` object from old to new column.
- `drop_duplicates`: optional `subset`, `keep` (`first` or `last`).
- `drop_na`: optional `subset`, `how` (`any` or `all`).
- `filter`: `column`, `op` (`eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `contains`), `value`.
- `to_numeric`: `columns`, `errors` (`coerce` or `raise`).
- `to_datetime`: `columns`, `errors` (`coerce` or `raise`).
- `strip_strings`: `columns`.
- `fill_na`: `column`, `value` or `strategy` (`mean`, `median`, `mode`).
- `convert_unit`: `column`, `factor`, optional `offset`; records the reversible formula.
- `standardize`: `columns`, `method` (`zscore` or `minmax`), optional `in_place`; writes new columns by default and records parameters.
- `flag_outliers`: `columns`, `method` (`iqr` or `zscore`), `threshold`; adds `<column>__outlier` and retains rows.

Do not use outlier flagging as implicit deletion. If the task requires exclusion, add an explicit `filter` step and explain it in the report.

## Analyses

Every analysis has `id`, `type`, and usually `dataset`.

- `descriptive`: `columns`, optional `group_by`; writes n, missing, mean, sd, median, quartiles, min, max.
- `group_compare`: `numeric`, `group`, `test` (`auto`, `ttest`, `anova`, `mannwhitney`, `kruskal`), optional `pairwise`; writes group summaries, assumptions, test, effect size, confidence interval, and p-value.
- `correlation`: `columns`, `method` (`peson` corrected by runner to `pearson`, or `spearman`); writes matrix and pairwise n.
- `regression`: `formula` preferred, or `x` and `y`; writes coefficients, confidence intervals, p-values, R², n, and diagnostics.
- `classification`: `target`, optional `features`, `test_size`, `random_state`; runs a standardized logistic-regression baseline with stratified holdout and confusion matrix.
- `sql`: `path`, `query`; writes exact query and returned rows.

The runner uses pandas, NumPy, SciPy, statsmodels, and matplotlib when available. Missing optional packages become explicit errors, not fabricated results.

## Figures

Supported types: `bar`, `box`, `scatter`, `line`, `histogram`, `heatmap`, `confusion_matrix`. A confusion matrix uses `analysis` to reference a classification result.

Common fields: `id`, `type`, `dataset`, `title`, `x`, `y`, optional `hue`, `columns`, `method`, `output`. Figures are saved as both PNG and SVG. A heatmap uses `columns` and optional `method`.

## Report and contract

`report` accepts `title`, `summary`, `conclusions` (list), and `limitations` (list). The runner adds source, cleaning, analysis, figure, and QA sections from actual outputs.

`contract_values` maps original contract field names to computed JSON values. `artifacts` maps them to output paths. The runner also fills common fields such as `cleaned_data`, `analysis_results`, `figures`, `report`, `sources`, `quality`, and `changes` when those keys exist in the contract.


## Joins

```json
{"id": "joined", "left": "measurements", "right": "specimens", "on": "specimen_id", "how": "left", "validate": "many_to_one"}
```

The runner records left/right row counts, output rows, unmatched rows, requested cardinality validation, and any pandas merge error. The joined table becomes a cleaned dataset available to later analyses.

## Requirements

```json
{"id": "R1", "requirement": "Compare the prespecified endpoint by group", "evidence": ["compare", "report.md"], "required": true}
```

Evidence references may be analysis ids, output-relative artifact paths, or input-relative source paths. Missing required evidence keeps the final status partial.

## Nested output contracts

Contracts may be nested. Values can be supplied with dot paths or nested objects:

```json
{
  "output_contract": {"results": {"cleaned": {"type": "path", "required": true}}},
  "artifacts": {"results.cleaned": "cleaned/main.csv"}
}
```

The runner preserves the nested shape in `result.json.output_contract` and reports missing leaf paths in `contract_gaps`.
