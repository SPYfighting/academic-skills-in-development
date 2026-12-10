# Design-aware statistical analysis Skill

A loadable text Skill and executable Python pipeline for auditable descriptive and inferential statistics. It reads the actual `case.json`, `task.md`, dictionaries, CSV/TSV/JSON files, and SQLite databases; it does not contain official benchmark answers.

## What it adds

- Exact `task.md` line and `output_contract` compilation, per-requirement plan bindings, a fail-closed preflight, and stale-plan hash checks—without inferring design, units, pairing, or methods.
- Explicit independent, paired-wide, paired-long, two-group, multi-group, and categorical designs.
- Task-specified method precedence; conservative `auto` selection only when no method is specified.
- Missing, duplicate, numeric-coercion and IQR-outlier accounting without silent deletion or zero filling.
- Descriptive n/mean/SD/median/quartiles/range/skewness and mean CI.
- Welch/Student t, Mann–Whitney, classic/Welch ANOVA, Kruskal–Wallis, paired t, Wilcoxon, chi-square, 2×2 Fisher exact, Pearson/Spearman.
- Contrast estimates and CIs, design-matched effect sizes and CIs, Tukey HSD or Holm multiplicity control.
- **v3 single-variable delta:** a structured interpretation card for every analysis, including descriptive, limited, and failed analyses. Each card is bound to the current statistic/df/p, estimate/CI and effect-size/CI; states arithmetic direction and unit/dimensionless meaning; and is shown in the report and checked by QA.
- Honest `limited`/`partial` output for small samples, zero variance, unavailable diagnostics, sparse tables, unknown units, and failures.
- Original `output_contract` materialization with computed references, plus independent numerical and interpretation-binding QA.

## Install and run

Python 3.10+ is recommended. Install dependencies from `requirements.txt`; no package is vendored.

```bash
python3 -m pip install -r requirements.txt
python3 scripts/discover.py --input examples/minimal --work /tmp/stat-skill-work
python3 scripts/preflight.py --input examples/minimal --work /tmp/stat-skill-work
python3 scripts/preflight.py --input examples/minimal --work /tmp/stat-skill-work \
  --plan examples/minimal/analysis_plan.json
python3 scripts/analyze.py --input examples/minimal \
  --work /tmp/stat-skill-work --output /tmp/stat-skill-output \
  --plan examples/minimal/analysis_plan.json
python3 scripts/verify.py --output /tmp/stat-skill-output \
  --plan examples/minimal/analysis_plan.json
```

In the official harness use `/input`, `/app/work`, `/app/output`, and the installed `/skills/weekly-skill` path as specified in `SKILL.md`. A normal completed run returns 0. An honest partial or limited run returns 2; verification failure returns 1.

## Plan and output

The agent must review `analysis_plan.template.json` against the real task and dictionary. Compile-only preflight first writes exact task requirements and contract leaves; the plan then declares sources, units, design, methods, confidence level, seed, figures, contract references, and a binding for every requirement. The gated preflight checks coverage and references but not scientific semantics. `scripts/stats_methods.py` performs calculations; `scripts/interpretation.py` only binds explanations to those results; `scripts/analyze.py` enforces a current passed gate and handles evidence and outputs; `scripts/verify.py` independently recomputes supported core results and checks planning, contract, and interpretation evidence.

Runtime output includes `result.json`, `plan_review.md`, `analysis/task_contract.json`, cleaned data, per-analysis JSON/CSV, `analysis/interpretation_index.json`, SQL text, optional PNG+SVG figures, a Markdown report, run log, and QA. The original contract remains authoritative. Unresolved fields stay null and produce pending-human entries.

Each `interpretation_record` copies, rather than recomputes, the parent analysis values. Directions are arithmetic only (for example, A minus B or after minus before), never a guess that a higher endpoint is better. Unknown units remain unconfirmed; standardized effects are labeled dimensionless. Non-significance is not equivalence, a CI is not an individual-value range, and statistical evidence alone does not establish practical importance or causation.

## Minimal synthetic example

`examples/minimal/` contains a two-independent-group dataset with a missing value and exact duplicate. It is explicitly synthetic, not an official case. The plan authorizes exact-duplicate removal and requests Welch t. `EXPECTED.md` describes the expected shape and the independently reproducible A−B estimate of −2 mm without hard-coding the pipeline output.

## Tests

```bash
python3 -m pytest -q tests/test_pipeline.py
python3 -m pytest -q tests/test_preflight.py
python3 -m pytest -q tests/test_interpretation.py
python3 tests/run_scenarios.py --root /tmp/stat-skill-scenarios
```

Tests cover the original nine statistical checks, five preflight positive/negative checks, and seven new interpretation positive/negative checks. The interpretation tests cover descriptive/completed/limited/failed cards and demonstrate rejection of a missing card, tampered p-value, reversed direction, and stale index. Seven end-to-end scenarios cover independent two-group and three-group inference, paired wide/long, categorical association, small-sample zero variance, SQLite, explicit method precedence, multiplicity, effect-size intervals, and output contracts. Scenario inputs and outputs are generated outside the submission directory.

## Limits

This is not experiment design, power analysis, causal inference, or a universal AutoML tool. Preflight proves only exact-line traceability, reference resolvability, and current-file hashes; it cannot judge whether a binding or design is scientifically right. Interpretation cards prove numerical provenance and consistent arithmetic wording, not scientific-design validity or domain importance. Rank methods do not automatically test medians; chi-square on larger sparse tables is not labeled exact; bootstrap intervals are percentile intervals and retain their seed/valid-resample method. Unknown units limit domain interpretation. A correct computation cannot repair an incorrectly supplied design.

See `NOTICE.md` for documentation references and license boundaries, `SELFTEST.md` for recorded local verification (including exact v2/v3 numerical comparison and non-official UCI validation), and `CHANGELOG.md` for version deltas, platform scores, and rollback conditions.
