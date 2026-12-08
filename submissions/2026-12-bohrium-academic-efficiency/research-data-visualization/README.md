# Research Data Visualization — submission record

- Challenge: `challenge-9562cc8d`
- ARMI: `ARMI:2611.000056v1`
- Route: Harbor external verifier via `playground submit`
- Skill: `skills/research-data-visualization/`
- Version: `v1-deterministic-runner`
- Attempt: pending first submission
- Harbor score: pending
- GitHub bonus: `GITHUB_URL.txt` will point to the immutable skill commit

## Baseline hypothesis

A deterministic Runner plus a concise Agent workflow will outperform ad-hoc plotting code on completeness, correctness, reproducibility, and stable export. The first submission validates the full artifact chain, not a hidden-score prediction.

## Local validation

- Synthetic Chinese long table with missing values and duplicate records: 21/21 QA checks passed.
- UCI Iris CSV: 20/20 QA checks passed; petal scatter and sepal-length boxplot selected from task semantics.
- UCI Wine SQLite: 21/21 QA checks passed; correlation heatmap and alcohol-by-class mean±SD bar chart.
- Wide time-series CSV: 13/13 QA checks passed; automatic wide-to-long conversion.

These are local checks, not Harbor results.
