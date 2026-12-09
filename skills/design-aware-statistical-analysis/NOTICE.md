# Notice and third-party references

This submission contains original Skill text and Python code. No third-party source code or official benchmark answer is vendored. Statistical calculations are executed through installed dependencies; their licenses remain with those projects.

## Documentation consulted

1. **SciPy** — `ttest_ind` documentation, version 1.16.1: https://docs.scipy.org/doc/scipy-1.16.1/reference/generated/scipy.stats.ttest_ind.html . Used to confirm `equal_var=False` selects Welch's test and that the result provides a mean-difference confidence interval. `mannwhitneyu` documentation, version 1.16.2: https://docs.scipy.org/doc/scipy-1.16.2/reference/generated/scipy.stats.mannwhitneyu.html . Used to confirm independent-sample scope and exact/asymptotic/tie behavior. License confirmed from the versioned source: BSD 3-Clause, https://raw.githubusercontent.com/scipy/scipy/v1.16.1/LICENSE.txt . No SciPy code copied.
2. **statsmodels** — `pairwise_tukeyhsd`, version 0.14.6: https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.multicomp.pairwise_tukeyhsd.html . Used for Tukey adjusted p-values and simultaneous confidence intervals. `multipletests`, version 0.14.6: https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.multitest.multipletests.html . Used for Holm adjustment. License confirmed from the versioned source: BSD 3-Clause, https://raw.githubusercontent.com/statsmodels/statsmodels/v0.14.6/LICENSE.txt . No statsmodels code copied.
3. **Pingouin** — `compute_esci`, documentation version 0.7.0: https://pingouin-stats.org/generated/pingouin.compute_esci.html . Consulted as an alternative high-level effect-size-CI API and for the independent/paired distinction. License source checked: GPL-3.0, https://raw.githubusercontent.com/raphaelvallat/pingouin/v0.5.5/LICENSE . No Pingouin code was copied and it is not a dependency.

Documentation versions above identify the pages read, not a claim about the official runtime. Local executed versions are recorded in `SELFTEST.md`; each runtime records its own actual versions in `result.json`.

## Internal reference

Contract discovery architecture was informed by the user's existing `replayable-scientific-analysis` submission in the separate local task directory `2026-12学术效率-数据分析-科研多步骤数据分析Skill/outputs/v5/submission`. No file was copied verbatim. This implementation is newly scoped to design-aware statistical inference; the other task directory was not modified.

## Data and examples

All included example data are synthetic and explicitly labeled. No UCI row data, official case, hidden whiteboard, account credential, API key, or prepared official answer is included.
