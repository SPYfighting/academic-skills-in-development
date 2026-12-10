# VALIDATION v5

Environment: `work/.venv-wsl`, WSL2 Ubuntu 24.04, Python 3.12.3, numpy 2.5.5,
pandas 3.1.2, scipy 1.18.1, statsmodels 0.15.0, pytest 9.2.0.

All material is a local reconstruction of Concrete / Iris / Wine. It is not the
official fixed case set, and no platform score is claimed.

## Defect fixes, measured

| Defect | v4 behaviour | v5 behaviour |
|---|---|---|
| int64 group labels | Wine groups resolved 0 rows; Welch produced NaN and failed every check; Mann–Whitney produced NaN and `qa.json` failed to serialise | groups resolve 59/71/48 rows; `passed` |
| Tukey four-decimal reporting | 7 false failures on correct Iris output at 1e-9 | 0 failures, 41 checks on Iris |

Tamper demonstration on real Iris output: setting the first Tukey `p_adjusted` to
0.0123 leaves the default run at `exit=0, passed_with_warnings` and makes
`--strict` exit 1 with a named failure.

## Tests

- Inherited suite, unchanged: **19 passed** (`test_pipeline.py` 10,
  `test_preflight.py` 5, `test_paired_long_qa.py` 4).
- New `tests/test_family_qa.py`: **10 passed** — 4 positive (Pearson, Kruskal+Holm
  with integer labels, ANOVA+Tukey, paired_wide), 4 `--strict` tamper detections
  (Tukey p, Holm p, Kruskal statistic, Pearson CI), 1 advisory non-blocking,
  1 idempotence.
- `pytest tests`: **29 passed** in 252 s.
- End-to-end scenarios: 7/7 `qa=passed`; check counts 19/39/19/19/10/13/19.

## Byte-level comparison

Same work/output directory, same environment: v4 and v5 `analyze` differ only in
`result.json` (`runtime.updated_at`) and `run.log` (timestamps). `analysis/*`,
`report.md`, `cleaned/*`, `plan_review.md`, `task_contract.json` are byte-identical.
v4's own repeated runs differ in the same two files, so byte identity holds only
after normalising the run timestamp.

Against the archived macOS v4 artefacts, three classes differ and none come from
this change: `runtime.platform`/`runtime.python`, absolute snapshot paths, and
1e-16 to 1e-41 cross-platform numeric drift in p values and Shapiro/CI fields.

## Not verified

No official fixed cases, no baseline-agent comparison, no platform score.
Spearman is implemented but only Pearson is covered by tests. `welch_anova`
reaches no numeric recomputation and is registered as not recomputed. Package
documentation still describes the narrower v4 coverage; it understates rather
than overstates what runs.
