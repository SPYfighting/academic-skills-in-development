# Local self-test record

Recorded 2026-12-10 for v3. Included example/scenario data are synthetic. Additional local validation reused existing UCI snapshots in the separate task's research cache without modifying that task; those runs are **local, non-official validation**, not platform cases, whiteboards, prepared answers, or scores.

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

## Commands and inherited regression results

From the task directory, with `PYTHONDONTWRITEBYTECODE=1` and `python -B`:

```bash
work/.venv/bin/python -B -m pytest -q outputs/v3/submission/tests/test_pipeline.py
work/.venv/bin/python -B -m pytest -q outputs/v3/submission/tests/test_preflight.py
work/.venv/bin/python -B -m pytest -q outputs/v3/submission/tests/test_interpretation.py
work/.venv/bin/python -B outputs/v3/submission/tests/run_scenarios.py \
  --root work/v3-final-scenarios
```

Final results:

- v2 statistical unit tests, unchanged: **9 passed**.
- v2 preflight positive/negative tests, unchanged: **5 passed**.
- New interpretation-card positive/negative tests: **7 passed**.
- End-to-end scenarios: **7/7 reached the expected status and passed preflight and QA**.

| Scenario | Method | Overall / analysis status | Exit codes discover/preflight/analyze/verify | QA |
|---|---|---|---|---:|
| independent | Welch t | completed / completed | 0/0/0/0 | 41/41 |
| multi | classic ANOVA + Tukey | completed / completed | 0/0/0/0 | 37/37 |
| paired | paired t, wide | completed / completed | 0/0/0/0 | 38/38 |
| paired_long | paired t, long | completed / completed | 0/0/0/0 | 35/35 |
| categorical | Fisher exact | completed / completed | 0/0/0/0 | 35/35 |
| small_zero_variance | Welch not estimable | partial / limited | 0/0/2/0 | 35/35 |
| sqlite | explicitly requested Student t | completed / completed | 0/0/0/0 | 37/37 |

The small-zero-variance scenario intentionally returns analysis exit code 2 with null statistic/p/effect size and an unconfirmed-unit warning. Its limited card says that non-estimability is not evidence of no effect; QA still passes.

## New-variable positive and negative evidence

`tests/test_interpretation.py` actually demonstrates:

1. Descriptive and inferential analyses both receive cards; card estimate/effect payloads equal their parent analysis, A−B and mm/dimensionless meanings are explicit, and report/index agree.
2. Card generation leaves a deep-copied Welch result unchanged; limited output retains null statistic/p and a non-estimable explanation.
3. Paired direction is after minus before; an actually failed analysis receives a failed card, report entry, and passing structural QA rather than disappearing.
4. Deleting a card makes `verify.py` exit 1 at `compare.interpretation.exists`.
5. Changing only the card p-value makes verification exit 1 at `compare.interpretation.p_value`.
6. Reversing the card direction to B−A makes verification exit 1 at `compare.interpretation.direction`.
7. Changing only the index estimate makes verification exit 1 at `interpretation_index_matches_result`.

## Minimal example and independent numerical recomputation

The actual v3 sequence was discover → compile-only preflight → gated preflight → analyze → verify using `outputs/v3/submission/examples/minimal/`. Compile-only preserved one exact task line and five required contract fields; the gate passed. Analysis returned `completed` with no contract gaps; verification returned **66 checks, 0 failures**.

A separate work-only script, not importing `stats_methods.py`, recomputed from `cleaned/main.csv` after the explicitly authorized removal of one exact duplicate and exclusion of one missing measurement. **14 checks, 0 failures**:

- A=[1,2,3,4], B=[3,4,5,6]; n=4 per group;
- A−B = −2 mm;
- Welch t = −2.1908902300206647;
- df = 6;
- two-sided p = 0.07098765432098761;
- 95% CI = [−4.233714695164714, 0.23371469516471377];
- Hedges g = −1.3471246421591014.

The card estimate equals the parent estimate and states A minus B. No “significant”, equivalence, practical-importance, or causal claim is made.

## Exact v2/v3 numerical consistency

`work/v3-numeric-consistency.py` compared both versions on the same scientific inputs: seven scenario pairs, the minimal pair, and three local UCI pairs. For scenarios and UCI, v2 was rerun on the exact v3 input directories; minimal data/case/task/plan hashes were compared. The script checks exact JSON equality for **every v2 analysis field**, source hashes/row counts, quality, changes, overall status and contract gaps; allows only `interpretation_record` as a new analysis key; and separately checks card-to-parent statistic/df/p/estimate/effect/additional-effect bindings.

Actual result: **passed; 482 comparisons across 15 analyses; 0 failures**. Thus the local evidence shows no change to any existing v2 analysis field, including methods, diagnostics, descriptives, estimates, CIs, effect sizes, p-values, multiplicity-adjusted pairwise results, and limited degradation. Evidence: `work/v3-numeric-consistency.json` and `work/v3-final-numeric-consistency.log`.

## Local real-UCI plan/execution validation (not official cases)

The work-only harness reused only the existing UCI snapshots named in the task instruction. Concrete `.xls` was converted with xlrd 2.0.2; Iris and Wine raw text files were parsed with the documented column names. Source snapshots were not modified or copied into this submission. Source SHA-256 values remained:

- Concrete `Concrete_Data.xls`: `710076c66b9ca3f8050e7942f3dcbdbe04013534daeb0077ffd3079a52d8e0c4`, 1030×9;
- Iris `iris.data`: `6f608b71a7317216319b4d27b4d9bc84e6abd734eda7872b71a458569e2656c0`, 150×5;
- Wine `wine.data`: `6be6b1203f3d51df0b553a70e57b8a723cd405683958204f96d23d7cd6aea659`, 178×14.

Both v2 and v3 ran against the same `work/v3-uci/inputs/` tasks and plans. Methods were explicitly specified by those local tasks; none were inferred from dataset names.

| Local dataset | Explicit local validation analysis | v3 overall status | v3 contract gaps | v3 QA |
|---|---|---|---|---:|
| Concrete | Nine-variable descriptions; AgeDays–strength Pearson r and Fisher-z CI | completed | [] | 60/60 |
| Iris | Sepal length by species; independent three-species ANOVA + Tukey | completed | [] | 62/62 |
| Wine | Flavanoids by cultivar; independent three-cultivar Kruskal + Holm; unit null | partial (source unit absent) | [] | 60/60 |

A separate independent script, not importing `stats_methods.py`, recomputed Pearson r/p/CI, ANOVA F/p, three Tukey adjusted p-values, Kruskal H/p, and three pairwise Mann–Whitney raw/Holm p-values, plus row counts, contract/preflight/QA and Wine's honest unit degradation: **36 checks, 0 failures**. Evidence remains under `work/v3-uci/`; `work/v3-uci/v3-runs/independent-summary.json` records the summary. The Concrete conversion emitted a pandas warning that the xlrd engine is deprecated; conversion succeeded and the warning is not hidden.

## Known limits

Tests do not prove official-case performance, causal validity, practical importance, or relative Agent gains. Preflight checks exact visible task lines and structural references, not scientific semantics or unwritten requirements. Interpretation cards prove numerical provenance and consistent arithmetic wording, not correct study design or domain meaning. Paired-long numerical recomputation in the built-in verifier still covers paired-wide only; the exact v2/v3 comparison covers the paired-long output fields. Sparse RxC exact tests, mixed models, survival data, survey weights, and multiple imputation are outside scope. Bootstrap and noncentral-t interval methods are named explicitly and may differ from another package's defaults.

v1=69.3333 and v2=70.0 are recorded platform results; +0.6667 is near evaluation variability and does not establish preflight efficacy or reveal scoring details. v3 has not been submitted. The specified v3 GitHub tag/path has not been published because git operations were prohibited; the URL file is not evidence of anonymous HTTP availability.
