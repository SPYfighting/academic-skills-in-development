# Minimal synthetic example

This is a synthetic usage example, not a formal test case or prepared answer.

```bash
python scripts/run.py all \
  --input examples/minimal_case \
  --work /tmp/rdv-example-work \
  --output /tmp/rdv-example-output
```

Expected behavior: discover `data.csv`, produce a time-series line chart and a grouped bar chart, record the missing response row, annotate n and SD, export SVG/PDF/PNG, run QA, and fill the example output contract.
