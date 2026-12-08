# Research data visualization — reviewer guide

## Problem

A research figure is not just a picture. Its chart type, encodings, units, error definition, sample size, caption, editable source, export quality, and cleaning record must agree with the source data. Generic Agents often produce plausible-looking plots but omit the audit trail.

## Baseline architecture

```text
/input/case.json + task.md + actual files
  → discover schema and hashes
  → optional Agent plan / automatic plan
  → explicit cleaning records
  → deterministic statistics and chart rendering
  → SVG + PDF + 300-dpi PNG
  → recompute QA from source
  → contract-aware result.json
```

The Agent interprets task semantics and may write `plan.json`; the Runner enforces schema, statistics, export, and QA. This split keeps model requests low and makes repeated runs stable.

## Inputs and outputs

- Inputs: CSV/TSV/TXT, JSON/JSONL, Excel sheets, read-only SQLite tables; long and wide tables.
- Outputs: per-chart SVG/PDF/PNG, chart data CSV, statistics JSON, captions, source hashes, change log, selection rationale, QA, environment, code, and `result.json`.
- Contract: every `output_contract` field is copied to the top level of `result.json`; unknown fields remain null and force `partial`.

## Local validation

| Case | Input form | Result |
|-|-|-|
| Synthetic Chinese long table | CSV, missing + duplicate + time + group | 21/21 QA |
| UCI Iris | CSV, 150 rows | 20/20 QA |
| UCI Wine | SQLite, 178 rows | 21/21 QA |
| Wide time series | CSV, two value columns | 13/13 QA |
| Excel + JSON discovery | XLSX sheet + JSON | 13/13 QA |
| Significance | Explicit ANOVA plan | computed and annotated |
| Malformed plan | Invalid JSON | automatic fallback succeeded |
| No data | Empty source set | honest `partial`, no invented chart |

These are local checks, not Harbor scores.

## Synthetic examples

Line chart:

![Synthetic line chart](research-data-visualization-line.png)

Grouped bar chart with n and SD:

![Synthetic bar chart](research-data-visualization-bar.png)

The source CSV and runnable Skill are in `skills/research-data-visualization/examples/minimal_case/`.

## v2 contract-driven refinement

The first submission scored 68.3333/100 with no execution error. v2 changes one variable: task/case/schema contracts are compiled into an explicit plan and coverage report before rendering.

- `run.py contract` extracts only explicitly stated chart types, columns, units, error definitions, significance tests, log axes, panel labels, and output-contract fields.
- `all` writes `contract_report.json` and adds coverage checks to QA.
- Agent plans remain authoritative when explicit; conflicts are preserved and reported as warnings instead of silently rewritten.
- Result mapping is type-aware for JSON Schema output contracts and includes units, axis labels, legend labels, export formats, DPI, counts, and significance.

Local validation added a synthetic unit/SEM/ANOVA/panel/JSON-Schema case (18/18 QA) and an explicit-plan conflict case (preserved plan + visible warning). No hidden score is claimed. The v2 attempt `150671` scored 68.3333/100, identical to v1; the contract compiler produced no measurable gain. Quota 2/5.

![Contract-driven example](research-data-visualization-contract.png)

## Boundaries

- No invented data, units, significance, software state, or scores.
- No decorative illustration or image beautification.
- No automatic causal claims from correlation.
- No hidden-test claims; Harbor results are recorded only after scoring. Attempt `150524` scored 68.3333/100 with no execution error; the summary asks for a more complete and rigorous solution.
