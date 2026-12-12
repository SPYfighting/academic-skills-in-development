# result.json output schema

`result.json` always contains:

| Field | Meaning |
|---|---|
| `case_id` | Copied from the real case or plan |
| `status` | `success`, `partial`, or `unable_to_determine` |
| `summary` | Evidence-bound summary |
| `charts` | Parsed chart structures and extracted points/bars/measurements |
| `tables` | Parsed tables with headers, rows, units and source |
| `evidence` | Point/bar entries with pixel and source locations |
| `sources` | Input file paths, sizes and SHA-256 hashes |
| `uncertainties` | Missing, ambiguous or conflicting items |
| `change_records` | Version and generation method |
| `qa` | Checks and pass/fail status |
| `artifacts` | Relative output paths |
| `errors` | Runtime errors without fabricated replacements |
| `output_contract` | Mirror of the original case contract |
| `unresolved_output_contract_fields` | Required fields that could not be filled |

Every original `output_contract` field is also materialized at the top level. Contract wrappers named `fields`, `required_fields`, `result_fields` or `required_result_fields` are expanded to their listed field names; the wrapper name itself is not added to the result. A required field without evidence remains `null` and prevents `success`.

## Evidence entry

Each extracted XY point records:

- chart id and series name;
- data x/y and units;
- pixel coordinates;
- extraction method and `reading_type`;
- half-pixel error estimate;
- page/figure/panel/caption location from the plan.

## Status rules

- `success`: no errors, no uncertainties, no unresolved required contract fields, QA passed, and charts or tables contain evidence.
- `partial`: some real output exists but a required field, unit, calibration, source, tool or QA check is unresolved.
- `unable_to_determine`: reserved for cases where no defensible chart/table result can be produced; v1 currently uses `partial` with explicit errors rather than fabricating a result.
