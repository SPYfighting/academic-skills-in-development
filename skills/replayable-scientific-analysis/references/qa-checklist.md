# Final QA checklist

- [ ] `case_id` matches the input exactly.
- [ ] Every original `output_contract` leaf appears in the nested `output_contract` mirror; `contract_gaps` is empty.
- [ ] Every required task requirement has resolvable evidence; `requirement_gaps` is empty.
- [ ] Required null fields are explained in `uncertainties` or `pending_human`.
- [ ] Input hashes are unchanged from discovery.
- [ ] Every cleaning operation has before/after row counts and affected-row records.
- [ ] Cleaned row count equals the final ledger count.
- [ ] Descriptive statistics recompute from the cleaned CSV.
- [ ] Group tests, correlations, regressions, SQL outputs, and classification metrics recompute from cleaned data.
- [ ] Group comparisons report n, effect size, confidence interval, assumptions, and exact test.
- [ ] Figures are generated from the same cleaned/analysis data as the report.
- [ ] Report numbers point to analysis ids and artifact paths.
- [ ] SQL text is preserved and databases were opened read-only.
- [ ] Failures and partial stages remain visible in `result.json` and `run.log`.
- [ ] PNG and SVG figures exist and the SVG contains editable text.
- [ ] No token, credential, personal path, or hidden-case answer is present.
