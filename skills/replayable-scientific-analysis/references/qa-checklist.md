# Final QA checklist

- [ ] `case_id` matches the input exactly.
- [ ] Every original `output_contract` key appears at the top level and in the `output_contract` mirror.
- [ ] Required null fields are explained in `uncertainties` or `pending_human`.
- [ ] Input hashes are unchanged from discovery.
- [ ] Every cleaning operation has before/after row counts and affected-row records.
- [ ] Cleaned row count equals the final ledger count.
- [ ] Descriptive statistics recompute from the cleaned CSV.
- [ ] Group comparisons report n, effect size, confidence interval, assumptions, and exact test.
- [ ] Figures are generated from the same cleaned/analysis data as the report.
- [ ] Report numbers point to analysis ids and artifact paths.
- [ ] SQL text is preserved and databases were opened read-only.
- [ ] Failures and partial stages remain visible in `result.json` and `run.log`.
- [ ] PNG and SVG figures exist and the SVG contains editable text.
- [ ] No token, credential, personal path, or hidden-case answer is present.
