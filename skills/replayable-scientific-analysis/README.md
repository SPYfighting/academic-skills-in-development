# Replayable scientific analysis

An Agent Skill for multi-step research data analysis with explicit cleaning, statistical checks, figures, reports, and output-contract backfill.

## Install

Copy this directory to an Agent Skills location, or load it directly. Keep `scripts/` and `references/` next to `SKILL.md`.

## Use

```bash
python3 -B scripts/discover.py --input /input --work /app/work
# Edit /app/work/analysis_plan.template.json and save as analysis_plan.json
python3 -B scripts/run.py --input /input --work /app/work --output /app/output --plan /app/work/analysis_plan.json
python3 -B scripts/validate.py --input /input --work /app/work --output /app/output --plan /app/work/analysis_plan.json
```

The hidden case supplies the task and data. The Skill supplies a repeatable execution and evidence structure.

## Dependencies

Python 3.9+. The full workflow uses pandas, NumPy, SciPy, statsmodels, matplotlib, and scikit-learn for the optional classification baseline. Discovery and contract checks use the standard library. See `requirements.txt`.

## v2 additions

- Requirement-to-evidence coverage matrix.
- Nested output-contract materialization and leaf-level gap reporting.
- Validated many-to-one/one-to-many joins with unmatched-row accounting.
- Reversible unit conversion and z-score/min-max standardization.
- Optional standardized logistic-regression baseline with confusion matrix.
- Independent recomputation of group tests, correlations, regressions, SQL outputs, and classification metrics.

## Minimal example

`examples/minimal_case/` contains synthetic CSV data, a case contract, a task, and a plan. It is an interface example, not an organizer case or prepared answer.

## Limits

The runner implements common tabular analyses. A task that requires a specialized model, causal design, or domain-specific transformation needs an explicit Agent-authored extension and the same evidence rules. Structural validation does not replace scientific review.
