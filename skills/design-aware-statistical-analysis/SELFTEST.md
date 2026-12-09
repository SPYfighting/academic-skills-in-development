# Local self-test record

Recorded 2026-12-09 for v2. Included example/scenario data are synthetic. Additional local validation reused existing UCI snapshots in the separate task's research cache without modifying that task; those runs are not official cases, whiteboards, or scores.

## Environment

A local virtual environment outside `outputs/` was used. Actual versions:

- Python 3.12.14
- NumPy 2.5.5
- pandas 3.1.2
- SciPy 1.18.1
- statsmodels 0.15.0
- Matplotlib 3.11.2
- pytest 9.2.0
- xlrd 2.0.2 (work-only conversion of the existing Concrete `.xls`; not a Skill dependency)

The code declares broader minimum versions in `requirements.txt`; only the versions above were executed locally. Official runtime versions are recorded anew by `result.json`.

## Commands and results

From the task directory:

```bash
export PYTHONDONTWRITEBYTECODE=1
work/.venv/bin/python -B -m pytest -q outputs/v2/submission/tests/test_pipeline.py
work/.venv/bin/python -B -m pytest -q outputs/v2/submission/tests/test_preflight.py
work/.venv/bin/python -B outputs/v2/submission/tests/run_scenarios.py --root work/v2-scenarios
work/.venv/bin/python -B outputs/v2/submission/scripts/discover.py \
  --input outputs/v2/submission/examples/minimal --work work/v2-minimal-work
work/.venv/bin/python -B outputs/v2/submission/scripts/preflight.py \
  --input outputs/v2/submission/examples/minimal --work work/v2-minimal-work
work/.venv/bin/python -B outputs/v2/submission/scripts/preflight.py \
  --input outputs/v2/submission/examples/minimal --work work/v2-minimal-work \
  --plan outputs/v2/submission/examples/minimal/analysis_plan.json
work/.venv/bin/python -B outputs/v2/submission/scripts/analyze.py \
  --input outputs/v2/submission/examples/minimal --work work/v2-minimal-work \
  --output work/v2-minimal-output --plan outputs/v2/submission/examples/minimal/analysis_plan.json
work/.venv/bin/python -B outputs/v2/submission/scripts/verify.py \
  --output work/v2-minimal-output --plan outputs/v2/submission/examples/minimal/analysis_plan.json
```

Final strict-shell run results:

- Original statistical unit tests: **9 passed**. New preflight positive/negative tests: **5 passed**.
- End-to-end scenarios: **7/7 reached the expected status and passed preflight and QA**. Independent Welch: 16 checks; multi-group ANOVA: 12; paired wide: 13; paired long: 10; categorical Fisher: 10; small zero variance: 10; SQLite Student t: 12.
- The small-zero-variance scenario intentionally returns analysis exit code 2 with `status=partial`, `analysis_status=limited`, null statistic/p/effect size, and an unconfirmed-unit warning; QA still passes.
- Minimal compile-only preflight preserved one exact task line and five required contract fields; gated preflight passed. Analysis returned `completed` with no contract gaps; verification returned **18 checks, 0 failures**.
- Negative tests actually demonstrated rejection of a missing requirement binding, an unresolved required contract field, and a changed-after-preflight plan; the stale-plan run saved `partial` with `errors[0].stage=preflight` and no analyses.

## Numerical recomputation evidence

After the explicitly authorized removal of one exact duplicate and exclusion of one missing measurement, A=[1,2,3,4] and B=[3,4,5,6]. Independent QA recomputed from `cleaned/main.csv`:

- A−B = −2 mm;
- Welch t = −2.1908902300206647;
- df = 6;
- two-sided p = 0.07098765432098761;
- 95% CI = [−4.233714695164714, 0.23371469516471377].

These match `analysis/compare.json`. Hedges g = −1.3471246421591014 with an approximate noncentral-t 95% CI [−2.72499294952353, 0.10835513871183643]. No “significant” claim is made.

## Local real-UCI plan/execution validation (not official cases)

The work-only harness reused the existing UCI snapshots named in the task instruction. Concrete `.xls` was converted with xlrd 2.0.2; Iris and Wine raw text files were parsed with the documented column names. The source snapshots were not modified or copied into this submission.

| Local dataset | Rows | Explicit local validation analysis | Overall status | QA |
|---|---:|---|---|---|
| Concrete | 1030 | Nine-variable descriptions; explicitly requested AgeDays–strength Pearson r and Fisher-z CI | completed | 12 checks passed |
| Iris | 150 | Sepal length descriptions; explicitly requested independent three-species ANOVA + Tukey | completed | 14 checks passed |
| Wine | 178 | Flavanoids descriptions; explicitly requested independent three-cultivar Kruskal + Holm | partial (source unit absent) | 12 checks passed |

All three compile/gate runs passed and all `contract_gaps=[]`. A separate independent script, not importing `stats_methods.py`, recomputed Pearson r/p/CI, ANOVA F/p, three Tukey adjusted p-values, Kruskal H/p, and three pairwise Mann–Whitney raw/Holm p-values, plus row counts, contract/preflight/QA and Wine's honest unit degradation: **36 checks, 0 failures**. Evidence remains under the task `work/v2-uci/`; these are not the platform's fixed cases or answers.

## Known limits

Tests do not prove official-case performance, causal validity, or relative Agent gains. Preflight checks exact visible task lines and structural references, not scientific semantics or unwritten requirements. Paired-long QA checks structure/artifacts but its numerical paired-t recomputation currently covers paired-wide only. Sparse RxC exact tests, mixed models, survival data, survey weights, and multiple imputation are outside scope. Bootstrap and noncentral-t interval methods are named explicitly and may differ from another package's defaults.
