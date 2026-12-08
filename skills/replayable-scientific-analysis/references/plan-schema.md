# Analysis plan schema

`analysis_plan.json` is authored by the running Agent from the real task. Paths are relative to `/input`. The runner rejects a `case_id` that differs from `case.json`.

## Top level

| Field | Type | Meaning |
|---|---|---|
| `case_id` | string | Exact case identifier |
| `title` | string | Task-specific analysis title |
| `sources` | list | Data sources to load |
| `cleaning` | object | Cleaning steps keyed by source id |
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
- `flag_outliers`: `columns`, `method` (`iqr` or `zscore`), `threshold`; adds `<column>__outlier` and retains rows.

Do not use outlier flagging as implicit deletion. If the task requires exclusion, add an explicit `filter` step and explain it in the report.

## Analyses

Every analysis has `id`, `type`, and usually `dataset`.

- `descriptive`: `columns`, optional `group_by`; writes n, missing, mean, sd, median, quartiles, min, max.
- `group_compare`: `numeric`, `group`, `test` (`auto`, `ttest`, `anova`, `mannwhitney`, `kruskal`), optional `pairwise`; writes group summaries, assumptions, test, effect size, confidence interval, and p-value.
- `correlation`: `columns`, `method` (`peson` corrected by runner to `pearson`, or `spearman`); writes matrix and pairwise n.
- `regression`: `formula` preferred, or `x` and `y`; writes coefficients, confidence intervals, p-values, R², n, and diagnostics.
- `sql`: `path`, `query`; writes exact query and returned rows.

The runner uses pandas, NumPy, SciPy, statsmodels, and matplotlib when available. Missing optional packages become explicit errors, not fabricated results.

## Figures

Supported types: `bar`, `box`, `scatter`, `line`, `histogram`, `heatmap`.

Common fields: `id`, `type`, `dataset`, `title`, `x`, `y`, optional `hue`, `columns`, `method`, `output`. Figures are saved as both PNG and SVG. A heatmap uses `columns` and optional `method`.

## Report and contract

`report` accepts `title`, `summary`, `conclusions` (list), and `limitations` (list). The runner adds source, cleaning, analysis, figure, and QA sections from actual outputs.

`contract_values` maps original contract field names to computed JSON values. `artifacts` maps them to output paths. The runner also fills common fields such as `cleaned_data`, `analysis_results`, `figures`, `report`, `sources`, `quality`, and `changes` when those keys exist in the contract.
