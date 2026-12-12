# formula_plan.json schema

The Agent creates this file from actual source material. It supplies semantics and checks; it does not create formulas absent from the source XML.

```json
{
  "case_id": "copy-from-case.json",
  "summary": "Evidence-bound summary",
  "formula_semantics": [
    {"id": "source-formula-id", "evidence": {"page": 1, "section": "Methods", "xml_id": "source-formula-id"}, "notes": []}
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

## Numeric expressions

Allowed syntax: numeric constants, variable names, `+ - * / **`, parentheses, unary signs, and `sqrt`, `exp`, `log`, `ln`, `sin`, `cos`, `tan`. No attribute access, indexing, comprehensions or arbitrary calls. `expected_unit` is mandatory; the actual inferred unit is never borrowed as the expected unit.

## Units

v1 supports common SI/electrical/mechanical units and prefixes such as `m`, `u`, `n`, `k`, `M`, including composite forms like `m/s^2` and `kg*m/s^2`. Unknown units force a partial result.
