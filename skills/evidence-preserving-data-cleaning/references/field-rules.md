# Field decision rules for revision2

## Evidence order

1. Actual task and cleaning workorder.
2. Actual data dictionary, field semantics, per-metric unit and QC rules.
3. Actual source bytes and table schema.
4. The reviewed executable plan.
5. Outputs and ledger produced by the current run.

Dataset names, visual similarity, sample distributions, and anticipated grading artifacts are not evidence for a scientific transformation. There is no promised `quality-gold.md` input.

## Missing is a state, not a number

| Source state | Required result |
|---|---|
| True numeric `0` | Preserve and apply the metric's normal unit/QC rule |
| Blank dictionary sentinel | Blank output plus `source_blank`/`sentinel_to_missing` ledger event and meaning |
| `-999`, `ND`, etc. | Convert to blank only if listed for that field; retain the exact sentinel meaning |
| Malformed numeric | Blank output, `invalid_numeric` review; never parse a plausible substring |
| Unknown unit | Blank value/unit, `unknown_unit` review; never guess a factor |
| QC violation | Follow explicit null/flag action and review; never cap, winsorize, or replace unless a future explicit workorder adds that operation |

No mean, median, mode, interpolation, group fill, forward fill, or model-based imputation is implemented. Blank cells in the cleaned table are intentional and remain distinguishable through the ledger.

## Units and encoding

- Treat header mojibake, unit mojibake, and scientific-unit aliases as separate explicit mappings.
- Record original and repaired spellings. Do not run a generic “repair all text” codec round trip: valid scientific characters can be damaged.
- Use the factor for the named metric and target unit. `mg/L` and `μg/mL` may be numerically equivalent in a specific mass/volume context, but the workorder must state that mapping; the cleaner does not derive it from domain memory.
- Apply QC after conversion. Record exact Decimal input/factor/output. Canonicalizing `5.0` to `5` is a representation change preserved in the ledger, not a new scientific measurement.

## Duplicates

- A real key can combine sample, metric, batch, time, or other dictionary-declared fields. Do not drop a field merely to make duplicates disappear.
- Exact normalized-row duplication and same-key conflicting records are different events. Blank cells must also have the same original/action/reason provenance before a row counts as exact. The former may be dropped under an authorized keep rule; the latter defaults to retain-and-review.
- Casefold/trim/NFKC changes only the comparison key unless separately configured as an output transform. It does not prove semantic identity.
- Blank keys never form one large duplicate group. Fuzzy similarity is not a real key.

## Quality and human confirmation

The quality report is generated after writing outputs by rereading each cleaned CSV and grouping the final ledger. It distinguishes input rows, output rows, logged drops, field blank counts, and action counts. `row_lineage.csv` resolves source-to-output positions after row drops.

Human review is required for malformed rows, invalid numerics, unknown units, QC violations, semantic-category violations, blank duplicate keys, and duplicate candidates/conflicts. A human decision must be supplied as a revised explicit workorder; do not edit only the final CSV or report. Rerun from the unchanged input so every artifact remains consistent.

`status: "ok"` means execution and contract completion without pending review, not scientific universal validity. `partial` honestly identifies unresolved review/contract items. `error` identifies a failed execution. QA checks consistency but cannot validate an incorrect dictionary or unit factor.
