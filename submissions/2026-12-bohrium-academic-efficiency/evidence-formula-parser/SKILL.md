---
name: mathml-evidence-formula-parser
description: "Parse paper formulas from publisher XML or MathML into structure-preserving LaTeX, bind symbols to source definitions, record derivations, and run deterministic numeric and unit checks. Use when a task asks to read, explain, derive, or recompute equations from scientific papers with evidence."
---

# MathML evidence formula parser

## Purpose

Use this Skill when a task supplies paper text, publisher XML, MathML formula nodes, or formula images and asks for formula recognition, variable explanation, derivation, numeric substitution, or verification. Prefer actual MathML/XML structure over OCR. Never infer a missing formula or fill an unknown value with zero.

## Inputs

Read all actual materials:

- `/input/case.json` — case id and authoritative `output_contract`.
- `/input/task.md` — case-specific task and constraints.
- Publisher XML, derived formula XML, paper text and tables under `/input`.
- `environment/resources.yaml` when present.

Do not assume a formula schema from the title or old case labels.

## Workflow

1. Discover the case and MathML inventory:

   ```bash
   python3 -B /skills/weekly-skill/scripts/run.py \
     --input /input --output /app/output --work /app/work
   ```

   Without a plan this writes `case_profile.json`, `mathml_inventory.json`, a template plan and an honest partial result.

2. Read the actual XML and paper text. Create `/app/work/formula_plan.json` with:
   - formula semantics keyed by real source IDs;
   - variables with symbol, definition, unit, range, first-definition location, source and `definition_type`;
   - derivation steps with statement, reason, assumptions, approximations, boundary conditions, dependencies and evidence;
   - numeric checks with expression, variable values/units, expected value/unit, tolerance and evidence;
   - explicit claims that can be checked without inventing formulas;
   - any evidence-backed `contract_values`.

3. Run the deterministic workflow:

   ```bash
   python3 -B /skills/weekly-skill/scripts/run.py \
     --input /input --output /app/output --work /app/work \
     --plan /app/work/formula_plan.json
   ```

4. Review `formulas.tex`, `formulas.json`, variables, derivations, numeric checks, evidence, QA and `result.json`. Correct the plan only when the source justifies it.

## Output

Under `/app/output`:

- `result.json` with `case_id`, all real `output_contract` fields, status, sources, uncertainties, change records and QA.
- `formulas.json` and `formulas.tex` with source IDs and structure trees.
- `variables.json`, `derivations.json`, `numeric_checks.json`, `claims.json`, `evidence.json`, `qa.json`.

## Rules

- Preserve MathML fractions, subscripts, superscripts, matrices, fences, roots and operators.
- Keep source IDs and file paths for every formula.
- Separate `source_defined`, `context_inferred`, `common_knowledge` and `unspecified` variable definitions.
- Every derivation step must state why it holds and list assumptions, approximations, boundaries and dependencies.
- Numeric checks use a restricted AST; arbitrary Python is never executed.
- `expected_unit` is mandatory and is never borrowed from the actual result.
- Evidence sources must exist in the input manifest; `xml_id` and text locators must resolve to real source content.
- Duplicate formula semantics ids are conflicts and force partial.
- Units are converted to SI before evaluation; dimensional mismatches and tolerance failures are reported.
- If no formula representation or raw data exists, check only explicit claims and report `partial` or `insufficient_evidence`; do not reverse-engineer.
- Local synthetic tests are not official scores.

## References

- `references/plan-schema.md`
- `references/output-schema.md`
- `references/qa-checklist.md`
- `examples/` — explicitly synthetic interface examples.
