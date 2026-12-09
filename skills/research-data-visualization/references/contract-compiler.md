# Task and output contract compiler

`run.py contract` reads only `task.md`, `case.json`, and the discovered schema. It does not call a model and does not infer unstated scientific facts.

## Extracted requirements

- Explicit chart types: scatter, line, bar, box, histogram, heatmap, count.
- Mentioned columns using normalized names (underscores/spaces and unit suffixes are tolerated).
- Units only from a column suffix or an immediately associated unit phrase.
- Error definition only from explicit SD / SEM / 95% CI wording.
- Significance only from explicit ANOVA / t-test / Mann-Whitney / Kruskal wording.
- Log axes, sample-size, legend, caption, and panel-label requirements.

## Coverage report

`contract_report.json` separates:

- `requirements`: what the task explicitly asks for.
- `coverage`: what the resolved plan actually contains.
- `missing_chart_types`, `missing_units`, `error_covered`, `significance_covered`.
- `output_contract_fields`: the real field names, including JSON Schema `properties`.

`all` writes the report to `/app/output/contract_report.json`; `qa.json` fails required coverage checks when an explicit request is not represented.

## Agent plan precedence

An Agent may write `plan.json` for semantics the compiler cannot capture. Explicit plan values are preserved. If they conflict with the task contract, the coverage report and QA expose the conflict instead of silently rewriting the plan.
