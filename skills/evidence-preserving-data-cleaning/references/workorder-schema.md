# Executable cleaning workorder schema

The native plan is JSON with `schema_version: "evidence-preserving-cleaning-plan/v1"`. The cleaner intentionally accepts a small explicit vocabulary rather than guessing scientific intent. All source paths are relative to `/input` (or the example input root); absolute paths, `..`, and source symlinks are rejected.

## Explicit workorder adapter and mandatory preflight (v2)

`scripts/prepare_plan.py` accepts either a reviewed native plan or the explicit workorder schema below. It performs only mechanical name/schema adaptation; it never derives scientific rules from values, column names, distributions, or domain memory.

```json
{
  "schema_version": "evidence-preserving-workorder/v1",
  "case_id": "copy exactly from case.json",
  "tables": [
    {
      "id": "aggregate",
      "path": "table.csv",
      "columns": {"sample_id": {"type": "string", "semantic": "explicit dictionary semantic"}},
      "duplicate_rules": [],
      "header_map": {}
    }
  ],
  "contract_values": {},
  "artifacts": {},
  "uncertainties": []
}
```

- `tables` and `columns` mechanically become native `sources` and `fields`; `duplicate_rules` becomes `duplicates`. Field, unit, QC, sentinel, and duplicate rule bodies use exactly the native definitions below.
- Only `format`, strict `encoding`, and `delimiter` may default from the matching discovery profile. These are parser settings, not scientific semantics. `header_map` defaults to empty and `duplicate_rules` defaults to no declared duplicate rule; the adapter does not invent mappings or keys.
- Units, factors, sentinels, QC, output fields, and duplicate keys are never supplied by discovery. If omitted from the explicit workorder, they remain omitted and their zero counts are visible in `workorder_preflight.json`.
- Unknown keys at every rule level are errors. This catches misspellings such as `sentinel` instead of `sentinels` instead of silently dropping the intended rule. Unsupported schemas are rejected rather than approximately interpreted.
- Field `type` and reviewed `semantic` are mandatory. Unit conversion requires an explicit target, exactly one source selector, and nonempty exact Decimal factors. Contract-value/artifact keys must occur in the original output contract.
- Adaptation preserves declared field order because it is cleaned-column order. Preflight reads source headers strictly but changes no source value and creates no cleaned table.

Run after discovery, replacing the workorder path with the actual located file:

```bash
python3 -B "$SKILL_DIR/scripts/prepare_plan.py" \
  --input /input --workorder /input/actual_workorder.json \
  --work /app/work --output /app/output
```

Success writes `/app/work/cleaning_plan.json` and `workorder_preflight.json`. Failure writes an error report, replaces the generated plan with a non-executable empty-`sources` checkpoint so a previous valid plan cannot run stale, and, when `--output` is supplied, writes a contract-preserving error `result.json`. For a non-JSON or different documented workorder, transcribe only its explicit rules into a reviewed native plan, pass that plan to this same command, and record the adaptation limitation. `clean.py` independently repeats preflight into `execution_preflight.json` before any source snapshot or cleaned output, so calling the cleaner directly cannot bypass validation.

## Native top level

```json
{
  "schema_version": "evidence-preserving-cleaning-plan/v1",
  "case_id": "copy exactly from case.json",
  "sources": [],
  "contract_values": {},
  "artifacts": {},
  "uncertainties": []
}
```

- `sources`: one or more actual transcription tables. Remove dictionary/rule candidates discovered as tables.
- `contract_values`: optional values for original top-level `output_contract` keys. Values must come from this run or explicit case instructions. Common artifact fields are mapped automatically; arbitrary scientific answers are not.
- `artifacts`: optional contract-key to output-relative artifact mapping. Declared file paths are checked by QA.
- `uncertainties`: limitations to retain in `result.json`.

## Source

```json
{
  "id": "aggregate",
  "path": "table.csv",
  "format": "csv",
  "encoding": "utf-8-sig",
  "delimiter": ",",
  "header_map": {"mojibake_header": "sample_id"},
  "fields": {},
  "duplicates": []
}
```

- `id` is unique and determines `cleaned/<id>.csv`. Discovery adds a `REVIEW_REQUIRED...` role marker; confirm the source is a real transcription table and remove that marker before execution.
- `format` may be `csv` or `tsv`. `delimiter` can be explicit; otherwise the source suffix/CSV sniffer determines parsing only, not scientific semantics.
- `encoding` should come from strict discovery or the workorder. Supported strict discovery candidates are UTF-8/UTF-8 BOM, UTF-16, and GB18030. Malformed input is not decoded with replacement characters.
- `header_map` is an exact raw-header to mapped-header mapping. It is the only header-repair mechanism. Mapped names must be nonblank and unique.
- `fields` is an ordered object: each key is an output column, each value is a field rule below. Output columns not listed here are not invented.
- Source rows are physical CSV record numbers including the header as row 1. Extra-width rows are dropped and flagged; short rows are padded only with missing blanks and flagged, never with inferred values.

## String field

```json
{
  "source_column": "raw_sample_id",
  "type": "string",
  "semantic": "sample identifier from dictionary vX",
  "transforms": ["trim", "unicode_nfkc"],
  "encoding_map": {"broken exact spelling": "repaired spelling"},
  "value_map": {"old authorized code": "new authorized code"},
  "sentinels": {"": "not_reported", "NA": "not_available"},
  "allowed_values": ["A", "B"],
  "on_violation": "null"
}
```

- `source_column` defaults to the output field name. `semantic` is required documentation and must be reviewed against the actual dictionary; the discovery placeholder `REVIEW_REQUIRED` is rejected. Cite the dictionary/rule version in the semantic text or surrounding report.
- `transforms` is optional and defaults to no transformation. Supported ordered transforms: `trim`, `casefold`, `unicode_nfkc`. Use only authorized transforms, especially for identifiers.
- `encoding_map` then `value_map` apply exact whole-cell mappings after transforms. No fuzzy or automatic encoding repair occurs.
- Blank/sentinel values become empty output cells with their dictionary meaning in the ledger. They are never replaced with zero or a statistic.
- `allowed_values` checks dictionary categories. `on_violation` is `null` (blank and review) or `flag` (retain and review).

## Decimal/integer field with unit and QC

```json
{
  "source_column": "glucose_raw",
  "type": "decimal",
  "semantic": "published glucose aggregate",
  "encoding_map": {"broken exact numeral": "1.2"},
  "sentinels": {"-999": "not_detected", "": "not_reported"},
  "unit": {
    "source_column": "glucose_unit_raw",
    "output_column": "glucose_unit",
    "target": "mg/dL",
    "aliases": {"broken exact unit": "mg/dL"},
    "factors": {"mg/dL": "1", "mmol/L": "18"}
  },
  "qc": {"min": "0", "max": "200", "on_violation": "null"},
  "qc_by_key": {
    "source_column": "metric",
    "rules": {
      "glucose": {"min": "0", "max": "200", "on_violation": "null"},
      "other_metric": {"min": "0", "max": "50", "on_violation": "flag"}
    }
  }
}
```

- Types `decimal`, `number`, `numeric`, and `integer` use `Decimal`; non-finite and malformed values become blank plus `invalid_numeric` review. Integer fields reject fractional values.
- A numeric field without `unit` performs no unit conversion. With `unit`, the source unit must be listed in `factors`; unknown/missing units become blank plus review. Factors are strings interpreted as exact decimals and multiply the source value.
- `unit.source_column` selects row-specific units. For a fixed source unit, use `"source_unit": "mg/L"` instead. `target` is required. `output_column` names a corresponding field declared as `{ "type": "unit", "source_column": "..." }`; unit fields are controlled by the numeric rule and are not processed independently.
- `aliases` is an exact storage/encoding map. It is not permission to infer an unlisted conversion.
- QC is applied **after conversion**, in the target unit. `min`/`max` default to inclusive; set `min_inclusive` or `max_inclusive` to false only when authorized. `allowed` optionally lists canonical numeric strings.
- `qc_by_key.rules[raw metric value]` overlays `qc`, enabling per-metric limits in long tables. Wide tables normally define a separate numeric field per metric. If a metric has no specific rule, only base `qc` applies; if neither exists, no QC is invented.
- `on_violation: "null"` leaves the value blank and requests review; `"flag"` retains the converted value and requests review. Neither option imputes.
- `decimal_places` and `rounding` are optional and should be used only when explicitly authorized. Default rounding when places are supplied is `ROUND_HALF_EVEN`; without places, exact Decimal multiplication is retained and canonicalized without binary float.

## Duplicate rule

```json
{
  "keys": ["sample_id", "metric", "batch"],
  "normalize": ["trim", "casefold"],
  "action": "drop",
  "keep": "first",
  "conflicts": "review"
}
```

- `keys` must name output fields and must be the real keys authorized by the dictionary/workorder. Normalization defaults to none and supports `trim`, `casefold`, `unicode_nfkc`.
- Blank keys are retained and reviewed; they are not grouped together.
- `action: "flag"` retains every candidate group and requests review.
- `action: "drop"` with `keep: "first"` or `"last"` deletes non-kept rows only when their complete cleaned rows are identical and blank cells have identical original/action/reason provenance. Thus two different invalid sources that both became blank are not mislabeled as exact duplicates. Original order determines first/last.
- If complete cleaned rows conflict and `conflicts: "review"` (the safe default), all rows are retained and reviewed. `conflicts: "drop"` is available only for an explicit workorder that authorizes the same keep rule even for conflicts.
- Every dropped/candidate/conflicting row receives a row-level ledger event containing the raw row and normalized duplicate key. Similarity outside these declared keys is never used.

## Contract completion

The original contract may be an object whose keys are required fields or a list of strings/objects with `name`, `key`, or `field`. Discovery preserves the raw contract and extracts those top-level names. The result always contains `case_id` and each extracted name.

The cleaner structurally maps common cleaned-data, quality, ledger, lineage, review, source, uncertainty, QA, report, and status names. Explicit non-null `contract_values[name]` and `artifacts[name]` take precedence. Other names remain null and appear in `unresolved_output_contract_fields`; this is an honest partial result, not a prompt to fabricate content.
