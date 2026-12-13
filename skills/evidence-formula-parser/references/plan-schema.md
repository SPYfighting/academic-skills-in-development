# formula_plan.json schema

The Agent creates this file from actual source material. It supplies semantics and checks; it does not create formulas absent from the source XML.

```json
{
  "case_id": "copy-from-case.json",
  "summary": "Evidence-bound summary",
  "formula_semantics": [
    {"id": "source-formula-id", "evidence": {"page": 1, "section": "Methods", "xml_id": "source-formula-id"}, "notes": [], "recomputation": {"status": "symbolic_only", "reason": "Only when no numerical recomputation is supported; state the source-bound reason."}}
  ],
  "variables": [
    {
      "symbol": "v",
      "definition": "Voltage across the resistor",
      "unit": "V",
      "range": "v > 0",
      "range_status": "applicable",
      "first_definition": "Section 2, first paragraph",
      "source": "artifacts/publisher-source.xml",
      "definition_type": "source_defined",
      "evidence": {"page": 1, "paragraph": "2.1"}
    }
  ],
  "derivations": [
    {
      "id": "step-1",
      "statement": "Substitute Ohm's law into the power definition.",
      "reason": "Both equations use the same voltage and current.",
      "assumptions": ["steady current"],
      "approximations": [],
      "boundary_conditions": ["R > 0"],
      "depends_on": ["source-formula-id"],
      "evidence": {"page": 1, "section": "Derivation"}
    }
  ],
  "numeric_checks": [
    {
      "id": "numeric-1",
      "formula_id": "source-formula-id",
      "expression": "i * r",
      "variables": {
        "i": {"value": 2, "unit": "mA"},
        "r": {"value": 1000, "unit": "ohm"}
      },
      "expected_value": 2,
      "expected_unit": "V",
      "tolerance": 1e-9,
      "tolerance_type": "absolute",
      "evidence": {"page": 1, "table": "Table 1"}
    }
  ],
  "claims": [
    {"id": "claim-1", "observed": 2.0, "expected": 2.0, "tolerance": 0.01, "evidence": {"page": 1, "text": "reported value"}}
  ],
  "contract_values": {},
  "uncertainties": []
}
```

## Formula IDs

Use the real MathML/XML `id` when available. If a source formula has no ID, the script assigns `formula-001`, `formula-002`, etc. and keeps the original structure. Plan semantics must refer to the assigned ID. Duplicate `formula_semantics` ids are rejected as conflicts; the first entry is retained and the result is partial.

## Evidence locations

Every variable, derivation, numeric check and claim must point to a real input source. `source` must appear in the discovered input manifest. Evidence must include `page`, `xml_id` or `locator`; XML ids are checked against the source XML and text locators are checked against the source text. Page-only locations are accepted as document locators when the source exists and the page is a positive integer. Missing or fabricated locations force errors/uncertainties and `partial`.

## Definition types

- `source_defined`: explicitly defined in the provided material.
- `context_inferred`: inferred from immediate context, not an explicit definition.
- `common_knowledge`: outside the provided material and labelled as such.
- `unspecified`: no defensible definition; must remain uncertain.

If `range` is empty, set `range_status` to `not_applicable` and give a non-empty `range_reason`. If the plan omits both, v1 explicitly annotates `range_status=not_applicable` with the reason “No range supplied in the formula plan; not inferred.” and marks `range_auto_not_applicable=true`; it never invents a range. Variable `evidence` must contain a real source location.

## Numeric expressions and executable witnesses

Allowed syntax: numeric constants, variable names, `+ - * / **`, parentheses, unary signs, and `sqrt`, `exp`, `log`, `ln`, `sin`, `cos`, `tan`. No attribute access, indexing, comprehensions or arbitrary calls. `expected_unit` is mandatory; the actual inferred unit is never borrowed as the expected unit.

`formula_id` is optional but should be supplied when the check recomputes a discovered formula. It must equal the real stable formula ID. An unknown ID is marked `unresolved`, adds an uncertainty and forces partial/QA failure. A numeric check without `formula_id` still receives a witness but is not silently attached to a formula.

Each numeric check produces `recomputation_witness` and a matching top-level entry in `recomputation_witnesses`:

- `inputs`: original value/unit, SI value, scale, dimensional normalized unit and readable conversion step;
- `substitution`: original expression and SI-valued expression, rendered without a second evaluation;
- `calculation_steps`: the evaluator's real intermediate values and units;
- `result`: actual/expected SI values and units, or `null` when evaluation cannot complete;
- `checks.dimension` and `checks.tolerance`: explicit `passed`, `failed` or `unable_to_determine` status, error, tolerance, comparison and units;
- `reason_code`, `reason`, `formula_link_status` and `experimental_validation=false`.

Absolute error/tolerance uses the SI unit corresponding to `expected_unit`. Relative error/tolerance is dimensionless and uses `abs(actual-expected)/max(abs(expected),1e-30)`. Division by zero, invalid real domains, missing inputs, unknown units and in-expression dimensional inconsistencies produce `unable_to_determine`; they never receive a fabricated numeric result. A completed check whose dimensions or tolerance fail has status `failed`, while retaining its real computed result.

Every formula also receives `recomputation`: linked witness IDs and aggregate status when checks exist, otherwise `not_recomputed` with a default reason. A source-reading Agent may instead declare `symbolic_only`, `insufficient_data` or `not_recomputed` and a reason in `formula_semantics[].recomputation`. These annotations do not turn symbolic parsing or simplification into experimental validation.

## Units

v1 supports common SI/electrical/mechanical units and prefixes such as `m`, `u`, `n`, `k`, `M`, including composite forms like `m/s^2` and `kg*m/s^2`. Unknown units force a partial result.
