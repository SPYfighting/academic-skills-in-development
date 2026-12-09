---
name: design-aware-statistical-analysis
description: "Analyze real CSV, TSV, JSON, or SQLite research data with explicit units, missing/duplicate/outlier accounting, independent or paired and multi-group or categorical design checks, SciPy/statsmodels inference, effect sizes, confidence intervals, multiplicity control, assumption diagnostics, cautious interpretation, and output-contract backfill. Use when statistical results must be executable and auditable rather than p-value-only."
---

# Design-aware statistical analysis

Use the actual case files to produce a reproducible analysis. This Skill contains methods and executable code, not official case answers.

## Non-negotiable runtime contract

1. Read `/input/case.json`, `/input/task.md`, all supplied data dictionaries, units, field semantics, and constraints **before** selecting a method.
2. Discover the real `case_id` and `output_contract`; preserve every original contract field in `/app/output/result.json`.
3. Work under `/app/work`; save final results and editable artifacts under `/app/output`.
4. Save an honest partial `result.json` early. Never replace an unresolved field with invented data or a prepared answer.
5. Task-specified methods take priority. Diagnostics may add warnings but must not silently replace an explicit method.
6. Missing values, exact/key duplicates, numeric coercion, outliers, query failures, small samples, zero variance, and unknown units must be visible. A p-value alone is never a sufficient answer.

## 1. Discover the actual inputs

```bash
python3 -B /skills/weekly-skill/scripts/discover.py --input /input --work /app/work
```

Read `/app/work/case_profile.json`, `/app/work/analysis_plan.template.json`, and the original task. The profile records file hashes, CSV schemas/samples, SQLite schemas, missing blank counts, exact duplicate counts, text/data-dictionary previews, the raw case, and the exact contract location.

Do not infer units, pairing, group roles, endpoint direction, exclusions, or causality from filenames such as Concrete, Iris, or Wine. Use the supplied dictionary and task. For SQLite, inspect table schemas and sample rows; open databases read-only and retain the executed query.

## 2. Write and review the analysis plan

Copy the template to `/app/work/analysis_plan.json`, then replace every review placeholder using actual evidence. Remove a `pending_human` item only after resolving it. See [references/plan-schema.md](references/plan-schema.md).

Before execution, write a design card in the plan/report:

| Decision | Required evidence |
|---|---|
| Outcome and field semantics | Task plus data dictionary; preserve source field names |
| Unit | Declared unit and conversion, if any; otherwise `null` and human review |
| Design | `independent`, `paired_wide`, or `paired_long`; never treat repeated measures as independent |
| Groups | Explicit levels/order and number; two-group tests are not used for three groups |
| Measurement level | `continuous` or `ordinal`; categorical association uses counts |
| Missing/duplicates | Count and rule; no zero filling or silent deduplication |
| Requested method | Exact task instruction; use `auto` only when the task does not specify |
| Family of comparisons | Define pairwise family and adjustment before looking at preferred p-values |

Minimum independent-group analysis:

```json
{
  "id": "primary",
  "type": "group_comparison",
  "design": "independent",
  "dataset": "main",
  "outcome": "measured_value",
  "group": "condition",
  "group_order": ["control", "treatment"],
  "method": "auto",
  "measurement_level": "continuous",
  "pairwise": true
}
```

Use [references/methods.md](references/methods.md) for estimands, effect sizes, intervals, diagnostics, and degradation rules. If a requested method is unsuitable, still honor it when computable, show diagnostics/warnings, and optionally label a separate sensitivity analysis—never silently switch.

## 3. Execute

```bash
python3 -B /skills/weekly-skill/scripts/analyze.py \
  --input /input --work /app/work --output /app/output \
  --plan /app/work/analysis_plan.json
```

The runner snapshots inputs under work, records source hashes and versions, writes cleaned tables and change ledgers, computes analyses, renders only planned figures, writes `report.md`, and checkpoints `result.json`. Exit code 2 means an honest partial/limited result; inspect it rather than hiding the failure.

## 4. Independently verify and inspect

```bash
python3 -B /skills/weekly-skill/scripts/verify.py \
  --output /app/output --plan /app/work/analysis_plan.json
```

Read `/app/output/qa.json`, `result.json`, `report.md`, analysis tables, cleaning changes, and figures. QA independently recomputes Welch/Student/Mann–Whitney, classic ANOVA, paired-wide t, and chi-square results where applicable, plus artifacts and case identity. Passing QA does not validate a wrong scientific design.

Check that:

- raw and analysis sample sizes reconcile with missing/duplicate changes;
- units and contrast direction are explicit;
- test statistic, df, exact method, p, effect size, and CIs agree;
- multi-group pairwise results have Tukey HSD or Holm adjustment;
- assumptions and warnings are visible, including low-power small-sample diagnostics;
- every original required contract field is populated by a computed reference or remains `null` with a specific pending item;
- interpretation does not call non-significance equivalence, a CI an individual range, or an association causation.

## Outputs

| Artifact | Content |
|---|---|
| `result.json` | Original `case_id` and contract fields, status, sources, analyses, quality, changes, uncertainties, pending review, runtime |
| `cleaned/*.csv` | Tables after only explicitly authorized duplicate policies |
| `analysis/*.json`, `*.csv` | Full statistical payload and tabular estimates |
| `analysis/*.sql` | Actual read-only SQLite query when applicable |
| `figures/*.png`, `*.svg` | Planned data-driven preview and editable vector |
| `report.md` | Answer-first numerical interpretation, methods, quality and limitations |
| `run.log` | Actual stage records and failures |
| `qa.json` | Independent numerical and structural checks |

## Boundaries

No experimental design, sample-size planning, automated causal claims, silent imputation, arbitrary outlier deletion, or guarantee of practical importance. Fisher exact is supported for 2×2 tables; larger sparse tables receive a chi-square warning rather than a false exact result. Unknown units permit limited numerical output but block domain-complete status. If a source or query fails, preserve successful stages and identify the exact failed source/stage.
