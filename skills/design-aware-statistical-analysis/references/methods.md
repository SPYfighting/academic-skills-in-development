# Statistical methods and interpretation rules

## 1. Estimate first, test second

Every inferential payload separates:

- `estimate`: effect on the original outcome scale when a single contrast is defined;
- `effect_size`: standardized or association measure matched to the design;
- `ci`: confidence level and computation method;
- `statistic`, `df`, `p_value`: the exact executed test;
- `diagnostics`, `warnings`, `missing_handling`: evidence needed to interpret it.

A p-value is not an effect size. Non-significance is not equivalence. A confidence interval estimates a population parameter, not a range containing 95% of individual observations. Practical importance requires domain thresholds that the pipeline does not invent.

## 2. Design and default choices

Task-specified methods always take precedence when computable. `auto` applies only when no method was specified.

| Design | Auto/default | Original-scale estimate | Effect size and interval |
|---|---|---|---|
| Two independent continuous groups | Welch t | First minus second mean difference; Welch CI | Hedges g; approximate noncentral-t CI |
| Two independent, explicitly requested equal variances | Student t | Mean difference; pooled-t CI | Hedges g; approximate noncentral-t CI |
| Two independent ordinal or marked small-sample non-normality | Mann–Whitney U | Hodges–Lehmann pairwise difference; percentile bootstrap CI | Rank-biserial correlation; percentile bootstrap CI |
| >2 independent continuous, no detected variance heterogeneity | One-way ANOVA | Pairwise Tukey mean differences and simultaneous CIs | Eta squared with bootstrap CI; omega squared also reported |
| >2 independent, Levene p<0.05 | Welch ANOVA | Pairwise Welch differences, Holm-adjusted p | Eta squared as descriptive model-independent decomposition, with explicit caveat |
| >2 independent ordinal or marked small-sample non-normality | Kruskal–Wallis | Pairwise Mann–Whitney estimates, Holm-adjusted p | Epsilon squared with bootstrap CI |
| Paired continuous | Paired t on after−before differences | Mean paired difference; paired-t CI | Cohen dz; noncentral-t CI |
| Paired ordinal or marked small-sample non-normal differences | Wilcoxon signed-rank | Median paired difference; bootstrap CI | Matched rank-biserial; bootstrap CI |
| Categorical counts, non-sparse | Pearson chi-square without Yates correction | 2×2 conditional odds ratio and exact CI | Cramér V; multinomial percentile bootstrap CI |
| 2×2 categorical with any expected count <5 | Fisher exact | Conditional odds ratio and exact CI | Cramér V with bootstrap CI |
| Two continuous variables | Pearson | Not applicable | Pearson r with Fisher-z CI |
| Ordinal association | Spearman | Not applicable | Spearman rho with paired bootstrap CI |

Mann–Whitney concerns distributions/stochastic ordering. It is a median test only under additional shape assumptions. Kruskal–Wallis has analogous limitations. Rank-based auto selection is a conservative sensitivity choice, not proof that a parameter test is invalid.

## 3. Assumptions are evidence, not a p-value ritual

- Shapiro–Wilk is computed for 3–5000 nonconstant observations. Outside that range it is explicitly unavailable; small samples have low diagnostic power.
- Levene uses the median center. Constant groups or groups with fewer than two values produce `not_estimable`, not a fabricated pass.
- Welch is the two-group default to avoid requiring equal variances.
- Marked small-sample non-normality means Shapiro p<0.01 with n<30, or absolute skewness >2 with n<50. Larger samples are not mechanically rerouted solely because Shapiro is significant.
- For categorical tables, expected counts are reported. If more than 20% are below 5, chi-square receives an approximation warning.
- Paired diagnostics apply to within-pair differences, not separately to pre and post measurements.

## 4. Multiplicity

For classic ANOVA, pairwise Tukey HSD controls the pairwise family and supplies simultaneous CIs. Other multi-group paths calculate all pairwise Welch or Mann–Whitney tests and Holm-adjust p-values across the complete pairwise family. Single omnibus tests are not relabeled as multiplicity-adjusted. Families must be declared in the plan/report; do not try several methods and retain the smallest p.

## 5. Missing, duplicates, and outliers

- Source quality reports missing cells, exact duplicate rows beyond first, duplicate key rows, and affected row indices.
- `duplicate_policy: report` retains duplicates with a warning. `drop_exact_first` is allowed only when explicitly authorized in the plan/task and writes a before/after ledger.
- Key duplicates are not collapsed automatically. Duplicate subject-condition pairs in long paired data stop that analysis as ambiguous.
- Each analysis reports its own available/complete-case exclusions. Missing never becomes zero.
- Numeric parsing failures are warned about; they are not silently converted into valid measurements.
- IQR outliers are flags only. Exclusion requires a task-authorized scientific rule and a separate recorded sensitivity analysis.

## 6. Degradation rules

- Two-group inference needs n≥2 per group; paired t needs at least two complete pairs. Wilcoxon additionally needs nonzero differences.
- Zero within-group/paired-difference variance leaves standardized effects and inferential p-values undefined. The observed difference may still be reported with a clear zero-variance caveat.
- All-identical samples do not yield a Kruskal–Wallis or correlation result.
- Unknown units do not invalidate dimensionless arithmetic, but they block domain-complete status and trigger human review.
- Fisher exact is restricted here to 2×2. Larger sparse tables retain chi-square with a warning, not an unsupported exact claim.
- Bootstrap CIs use the plan seed and report valid resample counts where applicable. They are percentile intervals, not guaranteed exact coverage.

## 7. Interpretation template

State: design and groups; n actually analyzed; outcome/unit and contrast direction; estimate and CI; effect size and CI; test statistic/df/p; multiplicity family; important diagnostics and exclusions; cautious conclusion. Use “associated with” or “observed difference” unless randomization and the actual design support a causal statement. Never write “proven effective” from p<0.05.
