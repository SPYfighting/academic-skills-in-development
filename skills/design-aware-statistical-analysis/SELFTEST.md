# Local self-test record

Recorded 2026-12-09. All data are synthetic; no official cases or scores were used.

## Environment

A local virtual environment outside `outputs/` was used. Actual versions:

- Python 3.12.14
- NumPy 2.5.5
- pandas 3.1.2
- SciPy 1.18.1
- statsmodels 0.15.0
- Matplotlib 3.11.2
- pytest 9.2.0

The code declares broader minimum versions in `requirements.txt`; only the versions above were executed locally. Official runtime versions are recorded anew by `result.json`.

## Commands and results

From the task directory:

```bash
export PYTHONDONTWRITEBYTECODE=1
work/.venv/bin/python -B -m pytest -q outputs/submission/tests/test_pipeline.py
work/.venv/bin/python -B outputs/submission/tests/run_scenarios.py --root work/scenarios
work/.venv/bin/python -B outputs/submission/scripts/discover.py \
  --input outputs/submission/examples/minimal --work work/minimal_run
work/.venv/bin/python -B outputs/submission/scripts/analyze.py \
  --input outputs/submission/examples/minimal --work work/minimal_run \
  --output work/minimal_output --plan outputs/submission/examples/minimal/analysis_plan.json
work/.venv/bin/python -B outputs/submission/scripts/verify.py \
  --output work/minimal_output --plan outputs/submission/examples/minimal/analysis_plan.json
```

Final strict-shell run results:

- Unit tests: **9 passed**.
- End-to-end scenarios: **7/7 reached the expected status and passed QA**. Independent Welch: 12 checks; multi-group ANOVA: 8; paired wide: 9; paired long: 6; categorical Fisher: 6; small zero variance: 6; SQLite Student t: 8.
- The small-zero-variance scenario intentionally returns analysis exit code 2 with `status=partial`, `analysis_status=limited`, null statistic/p/effect size, and an unconfirmed-unit warning; QA still passes.
- Minimal discovery found `/output_contract`; analysis returned `completed` with no contract gaps; verification returned **14 checks, 0 failures**.

## Numerical recomputation evidence

After the explicitly authorized removal of one exact duplicate and exclusion of one missing measurement, A=[1,2,3,4] and B=[3,4,5,6]. Independent QA recomputed from `cleaned/main.csv`:

- A−B = −2 mm;
- Welch t = −2.1908902300206647;
- df = 6;
- two-sided p = 0.07098765432098761;
- 95% CI = [−4.233714695164714, 0.23371469516471377].

These match `analysis/compare.json`. Hedges g = −1.3471246421591014 with an approximate noncentral-t 95% CI [−2.72499294952353, 0.10835513871183643]. No “significant” claim is made.

## Known limits

Tests do not prove official-case performance, causal validity, or relative Agent gains. Paired-long QA checks structure/artifacts but its numerical paired-t recomputation currently covers paired-wide only. Sparse RxC exact tests, mixed models, survival data, survey weights, and multiple imputation are outside scope. Bootstrap and noncentral-t interval methods are named explicitly and may differ from another package's defaults.
