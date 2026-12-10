---
name: design-aware-statistical-analysis
description: "Compile exact task/output-contract requirements into a traceability-gated analysis plan, then analyze real CSV, TSV, JSON, or SQLite research data with explicit units, missing/duplicate/outlier accounting, independent or paired and multi-group or categorical design checks, SciPy/statsmodels inference, effect sizes, confidence intervals, multiplicity control, per-analysis numerically bound interpretation cards, and independent QA. Use when statistical results must be complete, executable, and auditable rather than p-value-only."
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

## 2. Compile the task/contract, then write and gate the analysis plan

Compile the actual task and output contract **before** drafting the plan:

```bash
python3 -B /skills/weekly-skill/scripts/preflight.py --input /input --work /app/work
```

Read `/app/work/task_contract.json`. Every visible non-heading `task.md` line is preserved verbatim as `REQ-Lnnn` with a line-level source. The compiler does **not** infer design, units, pairing, endpoints, exclusions, or methods.

Copy `analysis_plan.template.json` to `/app/work/analysis_plan.json`, replace every review placeholder using actual evidence, and add one `requirement_bindings` entry per compiled requirement. Remove a `pending_human` item only after resolving it. See [references/plan-schema.md](references/plan-schema.md).

```json
{
  "requirement_bindings": {
    "REQ-L001": {
      "disposition": "planned",
      "analyses": ["primary"],
      "figures": [],
      "artifacts": ["report.md", "result.json:quality"],
      "contract_fields": ["analysis", "quality"],
      "note": "Evidence-based coverage note quoting or precisely paraphrasing the task requirement"
    }
  }
}
```

Use `disposition: "not_applicable"` or `"pending_human"` with a specific `reason` when justified; do not silently drop a requirement. Planned references must point to declared analyses, figures, artifacts, and actual contract leaves. Preflight checks structural coverage, not whether the scientific mapping is sensible.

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

Run the gate after reviewing the plan, and inspect `/app/work/plan_review.md` plus `/app/work/preflight.json`:

```bash
python3 -B /skills/weekly-skill/scripts/preflight.py \
  --input /input --work /app/work --plan /app/work/analysis_plan.json
```

The gate must return `status=passed`. It rejects unbound task lines, unresolved required contract fields, invalid analysis/contract references, template placeholders, missing explicit group-comparison designs, and non-declared methods. `analyze.py` also rejects a missing, failed, or stale preflight (plan/task/profile hashes must match).

## 3. Execute

```bash
python3 -B /skills/weekly-skill/scripts/analyze.py \
  --input /input --work /app/work --output /app/output \
  --plan /app/work/analysis_plan.json
```

The runner first enforces the current passed preflight, copies `plan_review.md` and `analysis/task_contract.json` into the output, snapshots inputs under work, records source hashes and versions, writes cleaned tables and change ledgers, computes analyses, renders only planned figures, writes `report.md`, and checkpoints `result.json`. Exit code 2 means an honest partial/limited or preflight-blocked result; inspect it rather than hiding the failure.

Every planned analysis receives an `interpretation_record`, including descriptive, limited, and failed analyses. The card is generated from the current result—not hand-copied or recomputed—and binds method/status/statistic/df/p, estimate/CI, effect/CI, arithmetic direction, units, warnings, and cautious narrative. Read `analysis/interpretation_index.json` and the per-analysis report cards. Direction never supplies endpoint valence: do not turn A−B into “better” without actual task evidence. Null statistic/p in limited output means not estimable, not no effect. Do not remove or manually rewrite a card to make QA pass; fix the underlying analysis or preserve the limitation.

## 4. Independently verify and inspect

```bash
python3 -B /skills/weekly-skill/scripts/verify.py \
  --output /app/output --plan /app/work/analysis_plan.json
```

Read `/app/output/qa.json`, `result.json`, `plan_review.md`, `analysis/task_contract.json`, `analysis/interpretation_index.json`, `report.md`, analysis tables, cleaning changes, and figures. QA independently recomputes Welch/Student/Mann–Whitney, classic ANOVA, paired-wide t, and chi-square results where applicable, plus preflight coverage, plan evidence, artifacts, contract gaps, and case identity. It also rejects missing interpretation cards, card/parent numerical mismatches, incorrect arithmetic direction or unit binding, missing report narratives, and stale indexes. Passing QA does not validate a wrong scientific design.

Check that:

- every exact task requirement has a reviewed binding and the current plan passed preflight;
- raw and analysis sample sizes reconcile with missing/duplicate changes;
- units and contrast direction are explicit;
- test statistic, df, exact method, p, effect size, and CIs agree;
- multi-group pairwise results have Tukey HSD or Holm adjustment;
- assumptions and warnings are visible, including low-power small-sample diagnostics;
- every original required contract field is populated by a computed reference or remains `null` with a specific pending item;
- every analysis, including descriptive/limited/failed, has a card whose statistic/df/p, estimate/CI and effect/CI exactly match the parent analysis and whose narrative appears in the report;
- card direction is arithmetic and units/dimensionless meanings agree with the declared plan; `analysis/interpretation_index.json` matches all cards;
- interpretation does not call non-significance equivalence, a CI an individual range, or an association causation.

## Outputs

| Artifact | Content |
|---|---|
| `result.json` | Original `case_id` and contract fields, status, sources, analyses, planning/preflight coverage, quality, changes, uncertainties, pending review, runtime |
| `plan_review.md`, `analysis/task_contract.json` | Exact task-line sources, requirement dispositions, contract leaves, and preflight findings |
| `cleaned/*.csv` | Tables after only explicitly authorized duplicate policies |
| `analysis/*.json`, `*.csv` | Full statistical payload, per-analysis `interpretation_record`, and tabular estimates |
| `analysis/interpretation_index.json` | All current interpretation cards keyed by analysis id |
| `analysis/*.sql` | Actual read-only SQLite query when applicable |
| `figures/*.png`, `*.svg` | Planned data-driven preview and editable vector |
| `report.md` | Answer-first numerical interpretation, methods, quality and limitations |
| `run.log` | Actual stage records and failures |
| `qa.json` | Independent numerical, structural, contract, and interpretation-binding checks |

## Boundaries

No experimental design, sample-size planning, automated causal claims, silent imputation, arbitrary outlier deletion, or guarantee of practical importance. The compiler/preflight does not understand scientific semantics or prove completeness beyond exact task lines and the supplied contract. Interpretation cards prove numerical provenance and consistent arithmetic wording, not study-design validity or domain importance. Fisher exact is supported for 2×2 tables; larger sparse tables receive a chi-square warning rather than a false exact result. Unknown units permit limited numerical output but block domain-complete status. If a source or query fails, preserve successful stages and identify the exact failed source/stage.
