# MathML evidence formula parser v1.0.2

A lightweight Agent Skill for structure-preserving paper formula parsing, variable evidence, derivation checks and numeric/unit verification.

## Quick start

```bash
python3 -B /skills/weekly-skill/scripts/run.py \
  --input /input --output /app/output --work /app/work
```

Inspect `case_profile.json`, `mathml_inventory.json` and the actual materials, then create `/app/work/formula_plan.json` using `references/plan-schema.md`.

```bash
python3 -B /skills/weekly-skill/scripts/run.py \
  --input /input --output /app/output --work /app/work \
  --plan /app/work/formula_plan.json
```

## Output

- `result.json` with real `output_contract` fields, status, sources, uncertainties, change records and QA.
- `formulas.json`, `formulas.tex`, `variables.json`, `derivations.json`, `numeric_checks.json`, `claims.json`, `evidence.json`, `qa.json`.

## Supported in v1

- Presentation MathML: identifiers, numbers, operators, fractions, sub/superscripts, roots, matrices, fences and common under/over scripts.
- Source-ID and file-path preservation.
- Agent-supplied variable semantics and derivation dependencies.
- Restricted arithmetic AST with SI conversion, dimensional checks, tolerances and intermediate values.
- Explicit claim checks when formulas are absent.

## Boundaries

- No OCR model, network access or automatic package installation.
- The Agent must read actual source text and provide evidence-bound semantics.
- Unknown MathML tags or units are reported, not silently dropped.
- No formula is inferred when the source has no formula representation.
- Local synthetic tests are not official scores.

## Files

- `SKILL.md` — Agent entry point.
- `scripts/` — discovery, MathML, unit, numeric, result and runner tools.
- `references/` — plan, output and QA contracts.
- `examples/` — explicitly synthetic minimal example.
- `SUBMISSION.md` — task/work/effect statement.
- `GITHUB_URL.txt` — planned public tag; release steward updates after push.
