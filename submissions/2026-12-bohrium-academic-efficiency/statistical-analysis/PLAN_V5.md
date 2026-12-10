# PLAN v5 — broader independent recomputation, two defect fixes

Baseline: v4 (`statistical-inference-v4.0.0`, attempt 153815 = 71.6667/100).

## What the audit found in v4

`scripts/verify.py` recomputed only part of the analysis surface, and carried two
latent defects that could cost more than the missing coverage:

1. **Group-label type mismatch.** `result["groups"]` holds string labels while a
   cleaned table may store the group column as int64. `frame[group] == "1"`
   matched zero rows on Wine, so group arrays were empty: Mann–Whitney produced
   NaN and verify wrote a `qa.json` that failed JSON serialisation, while Welch
   returned NaN and failed every comparison. Verified: Wine now resolves 59/71/48
   rows per group; v4 resolved 0.
2. **Tukey false failures.** `stats_methods` consumes statsmodels'
   `_results_table.data`, where p values and confidence limits are already
   formatted to four decimals. Comparing them at 1e-9 produced 7 failures on
   correct Iris output (6 CI endpoints and one `p_adjusted` of `0.0` against
   `8.29e-09`).

## Single variable

Independent numeric recomputation is extended to the main analysis families, with
a severity split: structural checks and exactly reproducible closed-form
quantities stay `error`; quantities that only exist in four-decimal reported form
are `advisory` and do not fail a correct run. New coverage: `correlation`
(n, df, statistic, p, Fisher-z CI), `kruskal` with Holm pairwise (group n, H, p,
df, effect size, U, raw and adjusted p), `anova` completion (df, eta², omega²)
plus Tukey pairwise, and `paired_wide` completion (df, CI, Cohen dz, direction).

Deliberately not recomputed and registered as `not_recomputed` with a reason:
every bootstrap-derived interval (effect-size CI, Hodges–Lehmann CI,
rank-biserial CI, Cramér's V CI). Rerunning the same RNG stream on the same code
tests nothing, and costs ~0.6 s per thousand resamples. Paired-long Wilcoxon is
also not added: the three public cases have no subject × condition long table.

## Unchanged

`analyze.py`, `stats_methods.py`, `preflight.py`, `discover.py` and all
references are untouched, so `result.json`, `report.md`, `analysis/*.json` and
`cleaned/*.csv` stay byte-identical to v4 apart from the run timestamp.

## Verification and rollback

Any inherited test failure, any new failure on correct output, or any change to
the analysed artefacts beyond `qa.json` and the run timestamp blocks submission.
If the platform score is ≤ 71.6667, v4 stays champion and v5 is archived.
