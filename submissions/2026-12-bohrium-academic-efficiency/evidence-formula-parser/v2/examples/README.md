# Synthetic minimal example

All files here are explicitly synthetic interface examples, not official cases, hidden tests, whiteboards or precomputed answers.

- `case.json` declares a small example `output_contract`.
- `source-formulas.mathml.txt` contains two synthetic MathML formulas with source IDs.
- `formula_plan.json` shows the semantics, `formula_id` backlink and numeric check an Agent writes from real source text.
- `example_output.json` is an illustrative result shape with a passed recomputation witness and a symbolic non-recomputation reason, not a formal test output.

Run the real self-test from the challenge workspace:

```bash
python3 work/run_v2_selftest.py
```
