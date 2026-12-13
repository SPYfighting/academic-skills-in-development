# result.json output schema

`result.json` always contains:

| Field | Meaning |
|---|---|
| `case_id` | Real case id |
| `status` | `success`, `partial`, or `unable_to_determine` |
| `summary` | Evidence-bound summary |
| `formulas` | MathML-derived LaTeX and structure trees with source IDs |
| `variables` | Symbol definitions, units, ranges, sources and definition types |
| `derivations` | Checked steps with assumptions, approximations, boundaries and dependencies |
| `numeric_checks` | Safe substitution results, SI values, dimensions, errors, intermediate values and an embedded executable witness |
| `recomputation_witnesses` | One witness per numeric check: original inputs/units, SI conversion, explicit substitution, steps, result/null, dimensional and tolerance status, reason and formula link |
| `claims` | Explicit non-formula metric/condition checks |
| `evidence` | Formula, variable, derivation and numeric-check source locations |
| `sources` | Input paths, sizes and SHA-256 hashes |
| `uncertainties` | Missing, ambiguous or conflicting items |
| `change_records` | Version and generation method |
| `qa` | Checks and pass/fail status |
| `artifacts` | Relative output paths |
| `errors` | Runtime errors without fabricated replacements |
| `output_contract` | Mirror of the original case contract |
| `unresolved_output_contract_fields` | Required fields that could not be filled |

Every original `output_contract` field is materialized at the top level. Common aliases such as `variable_table`, `derivation_steps`, `numeric_results`, `recomputation_results` and `qa_report` are filled from the corresponding generated structures. Contract wrappers named `fields`, `required_fields`, `result_fields` or `required_result_fields` are expanded to their listed field names; the wrapper name itself is not added to the result.

Each formula has a `recomputation` object. Linked checks aggregate to `passed`, `failed` or `unable_to_determine`; otherwise it records `not_recomputed`, `symbolic_only` or `insufficient_data` with an explicit reason. `recomputation_witnesses.json` is also exported and registered in `artifacts`. Witnesses concern deterministic arithmetic/dimensions only and always set `experimental_validation=false`.

## Status rules

- `success`: no errors, no uncertainties, no unresolved required fields, QA passed, and formulas or checked claims contain evidence.
- `partial`: real output exists but a formula, variable definition, unit, dependency, numeric check, source or required contract field is unresolved.
- `unable_to_determine`: reserved for no defensible output; v1 normally uses `partial` with explicit errors rather than inventing a result.
