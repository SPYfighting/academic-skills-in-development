# Synthetic minimal example

All files in this directory are explicitly synthetic interface examples. They are not official test cases, hidden cases, whiteboards or precomputed answers.

- `case.json` declares a small example `output_contract`.
- `chart_plan.json` shows the plan an Agent writes after reading a real image.
- `table.csv` is a synthetic accompanying table.
- `example_output.json` is an illustrative result shape, not a formal test output.

Run the real self-test from the challenge workspace:

```bash
python3 work/run_selftest.py
```
