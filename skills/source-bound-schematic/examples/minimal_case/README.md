# Minimal synthetic example

This is an illustrative example, not a formal test case and not a source of biological claims. It shows the interface of `source-bound-schematic`: a mechanism panel, a data panel, evidence IDs, and an editable SVG output.

Files:

- `case.json` — a representative case contract with `output_contract`.
- `task.md` — the case instruction.
- `notes.md` — synthetic source text.
- `expression.csv` — synthetic values.
- `spec.json` — the reproducible figure specification.
- `expected-figure.svg` — an example render (text-editable; no PDF/PNG committed).

Run from the skill directory:

```bash
python scripts/run.py discover --input examples/minimal_case --work /tmp/example-work
python scripts/run.py render --spec examples/minimal_case/spec.json --input examples/minimal_case --work /tmp/example-work --output /tmp/example-output
```
