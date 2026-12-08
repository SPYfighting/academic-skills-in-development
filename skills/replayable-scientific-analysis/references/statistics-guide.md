# Statistical choice guide

Choose the smallest defensible method that answers the task.

| Question | Data shape | Default |
|---|---|---|
| Summarize a variable | Any numeric column | Descriptive statistics with n and missing |
| Compare two independent groups | Numeric outcome, two groups | Welch t-test; Mann–Whitney if severely non-normal or ordinal |
| Compare >2 independent groups | Numeric outcome | ANOVA; Kruskal–Wallis when assumptions fail |
| Compare paired measurements | Two linked columns | Paired t-test; Wilcoxon signed-rank when appropriate |
| Association between two numeric variables | Paired observations | Pearson correlation; Spearman for monotonic/ordinal |
| Adjust for several predictors | Numeric outcome | OLS with prespecified formula; report diagnostics and limits |
| Establish a simple classification baseline | Numeric features + categorical target | Stratified holdout, scaling inside the pipeline, logistic regression, confusion matrix and metrics |
| Database question | SQLite tables | Explicit read-only query with join cardinality checks |

Always record sample sizes, units, missing handling, effect size, confidence interval, exact test, and multiplicity handling. A p-value alone is not an analysis result.

Assumption checks are evidence for method choice, not a pass/fail ritual. With very small samples, tests have low power; report that limit. With observational data, use association language. Do not invent randomization, independence, or exchangeability.
