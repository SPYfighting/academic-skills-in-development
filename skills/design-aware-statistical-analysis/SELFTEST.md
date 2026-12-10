# Local self-test record

Recorded 2026-12-10 for v4. Included example/scenario data are synthetic. Additional local validation reused existing converted UCI validation inputs under this task's `work/`; those runs are not official cases, whiteboards, answers, or scores.

## Baseline and environment

v4 was copied only from the v2 champion (`outputs/v2/submission/`). It does not contain v3's `scripts/interpretation.py`, interpretation-card tests, or interpretation-card QA. The archived v3 score was 69.6667 versus v2's 70.0; Harbor supplied no itemized feedback, so no specific score cause is inferred.

A local virtual environment outside `outputs/` was used. Actual versions:

- Python 3.12.14
- NumPy 2.5.5
- pandas 3.1.2
- SciPy 1.18.1
- statsmodels 0.15.0
- Matplotlib 3.11.2
- pytest 9.2.0

The code declares broader minimum versions in `requirements.txt`; only the versions above were executed locally. Official runtime versions are recorded anew by `result.json`.

## Commands and inherited regression results

From the task directory:

```bash
export PYTHONDONTWRITEBYTECODE=1
work/.venv/bin/python -B -m pytest -q outputs/v4/submission/tests/test_pipeline.py
work/.venv/bin/python -B -m pytest -q outputs/v4/submission/tests/test_preflight.py
work/.venv/bin/python -B -m pytest -q outputs/v4/submission/tests/test_paired_long_qa.py
work/.venv/bin/python -B outputs/v4/submission/tests/run_scenarios.py --root work/v4-final-scenarios
```

Actual results:

- v2 statistical unit tests: **9 passed**.
- v2 preflight positive/negative tests: **5 passed**.
- New paired-long positive/real-tampering tests: **5 passed**.
- End-to-end scenarios: **7/7 reached the expected status and passed preflight and QA**.

| Scenario | Method/status | v2 QA | v4 QA |
|---|---|---:|---:|
| independent | Welch t / completed | 16 | 16 |
| multi | classic ANOVA + Tukey / completed | 12 | 12 |
| paired wide | paired t / completed | 13 | 13 |
| paired long | paired t / completed | 10 | **19** |
| categorical | Fisher exact / completed | 10 | 10 |
| small zero variance | Welch / limited, overall partial | 10 | 10 |
| SQLite | explicit Student t / completed | 12 | 12 |

Only paired-long gained nine checks: n pairs, statistic, df, p, mean, CI low/high, Cohen dz, and direction. The zero-variance scenario intentionally returned analysis exit code 2 with null statistic/p/effect size and still passed QA. SQLite and explicit-method precedence did not regress.

The minimal synthetic example also ran discover → compile-only → gated preflight → analyze → verify for both versions on the same input. Both returned `completed`, `contract_gaps=[]`, and **18 QA checks, 0 failures**.

## Paired-long independent numerical evidence and tamper detection

The six synthetic after−before differences are `[1,1,0,1,2,2]` seconds. Independent reconstruction from the cleaned long table and SciPy recomputation gave:

- n = 6; mean difference = 1.1666666666666667 s; SD = 0.752772652709081 s;
- paired t = 3.796283011826483; df = 5; two-sided p = 0.01267660247801449;
- 95% CI = [0.3766802161747147, 1.9566531171586188];
- Cohen dz = 1.5498260496951668; direction = `post minus pre`.

The positive test independently checked all nine new QA rows. Four negative tests then modified the actual generated `result.json`, not a mock return value: adding 0.5 to the statistic, replacing p with 0.123456789, adding 0.25 to the CI lower bound, and reversing the direction to `pre minus post`. Each made `verify.py` return 1 and produced the expected failed QA row (`paired_long.statistic`, `.p_value`, `.ci_low`, `.direction`, respectively).

## Exact v2/v4 scientific-output consistency

`work/v4-numeric-consistency.py` compared both versions after running them on the exact same input directories for all seven scenarios, the minimal example, and three local UCI validation datasets. It compared every v2 analysis top-level field and all nested values, whole analysis objects, saved per-analysis JSON, source hashes/row counts/query, quality/changes/status/planning, and exact report/interpretation bytes. No new analysis fields were allowed.

Actual result: **508 comparisons across 15 analyses, 0 failures**. Input SHA-256 manifests are retained in `work/v4-numeric-consistency.json`. Thus the new variable changed QA only; it did not change statistical results or interpretation text.

## Local real-UCI independent validation (not official cases)

The existing local UCI validation inputs were copied exactly within this task's work directory (16 input/provenance files with identical hashes). Their original snapshot evidence remains:

- Concrete: 1030×9, source SHA-256 `710076c66b9ca3f8050e7942f3dcbdbe04013534daeb0077ffd3079a52d8e0c4`;
- Iris: 150×5, source SHA-256 `6f608b71a7317216319b4d27b4d9bc84e6abd734eda7872b71a458569e2656c0`;
- Wine: 178×14, source SHA-256 `6be6b1203f3d51df0b553a70e57b8a723cd405683958204f96d23d7cd6aea659`.

Both v2 and v4 ran on the same inputs. Concrete and Iris completed; Wine remained `partial` because the source dictionary supplies no measurement unit. All preflight checks passed, `contract_gaps=[]`, and v4 built-in QA passed (12/14/12 checks respectively).

A separate script that does not import `stats_methods.py` recomputed Pearson r/p/Fisher-z CI, ANOVA F/p, three Tukey adjusted p-values, Kruskal H/p, and three pairwise Mann–Whitney raw/Holm p-values, plus row counts, contract/preflight/QA and Wine's unit degradation: **36 checks, 0 failures**. Evidence is in `work/v4-uci/v4-runs/independent-summary.json`. These are local validation results only and are not included as prepared answers in the submission.

## Package audit and known limits

The final strict audit is recorded in `work/v4-package-audit.json` and `work/v4-final-package-audit.log`: **27 files, 188937 bytes total**, largest file `scripts/analyze.py` at 40261 bytes; all are within 50 files, 500KB/file, and 2MB total. All files passed strict UTF-8 text, Python AST/JSON and Ruby/Psych YAML checks. There were zero symlinks, binaries/NUL, caches, credential matches, personal absolute paths, prepared runtime/official-answer artifacts, or v3 interpretation-card files. The only added file was `tests/test_paired_long_qa.py`; the only changed executable was `scripts/verify.py`; the other seven changes were documentation/URL. The required v4 GitHub URL matched exactly.

Tests do not prove official-case performance, causal validity, relative Agent gains, or a future score. The new numerical QA covers completed paired-long paired-t only; it cannot validate an incorrectly supplied scientific design or condition mapping. paired-long Wilcoxon and other unsupported model checks were not added, preserving the single-variable scope. Sparse RxC exact tests, mixed models, survival data, survey weights, and multiple imputation remain outside scope. The v4 URL was not published or anonymously checked because git operations and platform submission were prohibited.
