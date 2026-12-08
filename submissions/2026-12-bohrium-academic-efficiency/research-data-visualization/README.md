# Research Data Visualization — submission record

- Challenge: `challenge-9562cc8d`
- ARMI: `ARMI:2611.000056v1`
- Route: Harbor external verifier via `playground submit`
- Skill: `skills/research-data-visualization/`
- Version: `v1-deterministic-runner`
- Attempt: `150524` (scored / partial)
- Harbor score: **68.3333 / 100**
- Harbor summary: “Received and graded in full. Solid — refine for a more complete and rigorous solution.”
- Worker job: `120793`
- Skill commit: `bbfd314bb6c60e0b1cdc760195571f6cba124fe6`
- Bundle SHA-256: `6fb0becdfb61026a200b4f0cf5b6247461d93c06aa506c1c724da798520b9d34`
- Quota: 1/5 used
- GitHub bonus: `GITHUB_URL.txt` will point to the immutable skill commit

## Baseline hypothesis

A deterministic Runner plus a concise Agent workflow will outperform ad-hoc plotting code on completeness, correctness, reproducibility, and stable export. The first submission validates the full artifact chain, not a hidden-score prediction.

## Local validation

- Synthetic Chinese long table with missing values and duplicate records: 21/21 QA checks passed.
- UCI Iris CSV: 20/20 QA checks passed; petal scatter and sepal-length boxplot selected from task semantics.
- UCI Wine SQLite: 21/21 QA checks passed; correlation heatmap and alcohol-by-class mean±SD bar chart.
- Wide time-series CSV: 13/13 QA checks passed; automatic wide-to-long conversion.

These are local checks, not Harbor results. The first Harbor submission is queued; no score is claimed yet.

## v2 — contract-driven execution

- Baseline: v1 attempt `150524`, 68.3333/100.
- Single variable: compile task/case/schema requirements into `contract_report.json`, enforce coverage in QA, and use type-aware output-contract mapping.
- Local validation: all v1 regressions passed; contract-semantics case 18/18; explicit plan conflict preserved with warning.
- Attempt: `150671` (scored / partial)
- Skill commit: `d2664a1e861db37bf5d38a48bc61ccc7cf3d5cbe`
- Bundle SHA-256: `dc2865a782673400ab5709df8edae4c11d603e4425bbec755ee28d3142ed9d26`
- Worker job: `120935`
- Score: **68.3333 / 100**, delta 0.0 versus v1
- Summary: identical to v1; no measurable gain
- Quota: 2/5 used
