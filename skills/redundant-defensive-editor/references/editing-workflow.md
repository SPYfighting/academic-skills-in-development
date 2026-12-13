# Editing workflow

1. Read the complete manuscript, research record, editorial requirements, case instructions, and output contract.
2. Mark protected spans: nonrandomized design, negative results, reported limitations, comparators, populations, conditions, author recommendations, locked text, numbers, units, and scientific symbols.
3. Additionally mark every operative qualifier whose deletion would change:
   - **causal strength:** `causes`, `contributes`, `suggests`, `may`, and `is associated with` are not interchangeable;
   - **scope and conditions:** cohort, population, dose, setting, follow-up, comparator, and phrases such as `only under these conditions`;
   - **sample and statistical uncertainty:** sample size, wide confidence interval, imprecision, limited power, and estimates that remain uncertain;
   - **noncausal interpretation:** association/correlation language and any explicit statement needed to prevent a causal reading;
   - **evidence status:** exploratory, preliminary, hypothesis-generating, speculative, proposed, confirmed, and established.
4. Find candidate unsupported doubts, universal-claim prebuttals, repeated vague retreats, and generic defensive padding. Keep v2's candidate categories unchanged.
5. For each candidate, decide `revise`, `keep`, or `review` from its function and supplied evidence. A surface pattern or caution-word count is not a decision.
6. Apply the qualifier conservation test: remove the candidate tentatively, compare the scientific proposition before and after, and restore the minimum supported qualifier if causal strength, scope, sample/conditions, uncertainty, noncausal meaning, or evidence status changes.
7. When defenses are stacked, delete only commentary that adds no distinct scientific proposition. If a qualifier is repeated, confirm that an equivalent operative qualifier survives at the claim before deleting a duplicate.
8. Write the complete revised discussion to `/app/work/revised.md` using the smallest necessary sentence-level edits. Zero changes is valid.
9. Write `/app/work/changes.md` with each major change and the exact material anchor supporting it. Note preserved operative qualifiers for potentially ambiguous deletions.
10. Run the installed `scripts/finalize.py build` command shown in `SKILL.md` to export `revised.md`, `changes.md`, `result.json`, and `qa.json`.
11. Return the complete revised discussion in the final response.

## Complete and differential examples

These are synthetic semantic examples, not fixed-case answers. Each acceptable revision is a complete proposition; each rejected revision shows the specific boundary loss to avoid.

| Function | Original with redundancy | Acceptable minimal revision | Rejected absolute revision |
|---|---|---|---|
| Correlation, not causation | `It must be emphasized that we cannot claim certainty. In this cohort, X was associated with Y, and this observational finding does not establish causation.` | `In this cohort, X was associated with Y; this observational finding does not establish causation.` | `X increased Y.` |
| Small sample and uncertainty | `We should be extremely careful here. In the pilot sample (n = 12), the estimated effect was 4.2 points, but the 95% CI was wide (−1.0 to 9.4), indicating imprecision.` | `In the pilot sample (n = 12), the estimated effect was 4.2 points, but the 95% CI was wide (−1.0 to 9.4), indicating imprecision.` | `The treatment improved the outcome by 4.2 points.` |
| Conditional scope | `Needless to say, no result applies everywhere. Under hypothermic conditions, the marker predicted outcome in adults older than 65 years.` | `Under hypothermic conditions, the marker predicted outcome in adults older than 65 years.` | `The marker predicted outcome.` |
| Exploratory boundary | `One might question every aspect of this finding. The exploratory subgroup analysis suggested a possible benefit, generating a hypothesis for testing.` | `The exploratory subgroup analysis suggested a possible benefit, generating a hypothesis for testing.` | `The subgroup analysis demonstrated benefit.` |
| Pure redundant stack | `We must be cautious. We should not overinterpret this. Further discussion is warranted. The response rate was 18% (9/50) in group A and 12% (6/50) in group B.` | `The response rate was 18% (9/50) in group A and 12% (6/50) in group B.` | `The response rate was higher in group A.` (unnecessarily drops exact reported values and denominators) |
| Negation and numbers | `We must remain cautious about everything. The between-group difference was not statistically significant (3.1 vs 2.8 points; p = 0.18); no benefit was detected for the secondary outcome.` | `The between-group difference was not statistically significant (3.1 vs 2.8 points; p = 0.18); no benefit was detected for the secondary outcome.` | `The groups were equivalent, and the secondary outcome was unaffected.` |

中文同样按命题功能判断，而不是按“谨慎/可能/相关”等词机械删除：

- 合格：`在本项探索性小样本研究（n = 18）中，X 与 Y 相关；该结果提示假设，尚不能证明因果关系。`
- 拒绝：`X 导致 Y，且已得到证实。`
- 纯冗余可删：`我们必须保持谨慎，也不应过度解读。`；但若后句是 `由于样本量较小，置信区间较宽`，样本与统计限定必须保留。

Never delete a necessary qualifier merely to sound confident. Never turn an unreported factor into a stated defect. Never change scientific meaning to reduce warning count or AI-like phrasing.
