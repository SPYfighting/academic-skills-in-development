# Minimal synthetic example

This is a small interface example, not an organizer case or prepared answer.

```bash
python3 -B scripts/discover.py --input examples/minimal_case --work /tmp/scidata-demo/work
python3 -B scripts/run.py --input examples/minimal_case --work /tmp/scidata-demo/work \
  --output /tmp/scidata-demo/output --plan examples/minimal_case/analysis_plan.json
python3 -B scripts/validate.py --input examples/minimal_case --work /tmp/scidata-demo/work \
  --output /tmp/scidata-demo/output --plan examples/minimal_case/analysis_plan.json
```

Expected behavior: one duplicate row is removed, one missing measurement remains null, the high value is flagged and retained, and the output contains cleaned data, descriptive statistics, a group comparison, PNG/SVG figures, a report, `result.json`, and `qa.json`.
