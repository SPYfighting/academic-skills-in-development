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

## v3 — figure design and visual QA

- Baseline: v1/v2 both 68.3333; v2 showed no measurable gain.
- Single variable: figure contract, multi-panel anti-redundancy, exact physical export, raw snapshot, palette audit, and rendered visual QA.
- Invocation: one required `all` command.
- Local validation: all prior regressions passed; v3-design 37/37, Iris 36/36, Wine 37/37; exact 183 mm PDF and 2161 px 300 dpi PNG verified.
- Open-source references: K-Dense `06ce43d` (MIT), academic-figure-skill `1df994` (Apache-2.0), agent-lab `34133b` (MIT), claude-code-templates `ac80012` (MIT). Concepts only; no source copied.
- Attempt: `151084` (scored / partial)
- Skill commit: `af05f093fb7533f57546d5b2d5cb45405969ea09`
- Bundle SHA-256: `0b7e236ea9b8b5783ed3b9f36920648e5cc44fdf555cebd6c74ba8aeef718255`
- Worker job: `121335`
- Score: **71.0 / 100**, delta +2.6667 versus v1/v2
- Summary: identical “Solid — refine for a more complete and rigorous solution.”
- Quota: 3/5 used

## v4 — explicit categorical count selection

- Baseline: v3 attempt `151084`, **71.0/100**. Public feedback contains no rubric breakdown.
- Hypothesis: explicit count/frequency tasks will produce a count chart even when unrelated numeric columns are present, improving chart-purpose alignment without changing other chart selection.
- Single change: `auto_plan` recognizes Chinese/English count and frequency requests, selects the first task-relevant categorical field, and suppresses the numeric-summary bar chart for that request.
- Local validation: focused mixed-column count scenario passed; the complete v3 regression suite passed in an isolated copy using the installed conda Python and Poppler tools.
- Attempt, score, bundle digest, and quota position: pending formal submission.
