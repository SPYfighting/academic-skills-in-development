# Evidence-Preserving Data Cleaning Skill

A deterministic Python Skill for **published aggregate-table transcriptions with explicit storage/encoding faults**. It follows the supplied data dictionary, per-metric unit/QC rules, and cleaning workorder. It does not treat the input as raw experiments, infer population statistics, impute missing/invalid source values, or depend on a gold-answer file.

## What it adds

- Read-only discovery of `case_id`, nested `output_contract`, file hashes, encodings, delimiters, schemas, and candidate tables.
- Mechanical adaptation of an explicit JSON workorder into the native plan, plus strict preflight that rejects unknown/misspelled rules, incomplete units, invalid keys, absent columns, and unknown contract mappings before cleaning.
- Explicit header/text encoding mappings, field semantics, sentinels, Decimal unit conversion, per-key QC, and real-key duplicate handling.
- Original-value → action → result evidence for every changed/invalid cell and dropped/candidate row.
- Source snapshots, row lineage, human-review queue, and a quality report recomputed from final outputs.
- Contract-preserving `result.json` plus QA for no-imputation policy, unchanged inputs, final cell/ledger agreement, row reconciliation, report recomputation, and artifact presence.

## Requirements

Python 3.9+; standard library only. No installation, network access, credentials, pandas, Java, or external service is required. The code is UTF-8 text and does not modify input files.

## Quick start: shipped synthetic example

From this directory:

```bash
python3 -B scripts/discover.py \
  --input examples/minimal_case --work /tmp/evidence-cleaning-work

python3 -B scripts/prepare_plan.py \
  --input examples/minimal_case \
  --workorder examples/minimal_case/cleaning_workorder.json \
  --work /tmp/evidence-cleaning-work \
  --output /tmp/evidence-cleaning-output

python3 -B scripts/clean.py \
  --input examples/minimal_case \
  --work /tmp/evidence-cleaning-work \
  --output /tmp/evidence-cleaning-output \
  --plan /tmp/evidence-cleaning-work/cleaning_plan.json
```

The example is synthetic and is **not a formal case answer**. Its expected executor result is `status: partial`, 11 input rows, 10 output rows, four human-review groups, no unresolved contract fields, and QA passing. Partial status is intentional: injected QC, unknown-unit, invalid-numeric, and same-key conflict faults need confirmation. The output includes `1.2 mmol/L → 21.6 mg/dL`, preserves true zero, and leaves sentinel/invalid cells blank.

Inspect:

```text
/tmp/evidence-cleaning-output/result.json
/tmp/evidence-cleaning-output/cleaned/aggregate.csv
/tmp/evidence-cleaning-output/change_ledger.json
/tmp/evidence-cleaning-output/quality_report.json
/tmp/evidence-cleaning-output/manual_review.json
/tmp/evidence-cleaning-output/qa.json
```

## Use in the harness

The evaluator normally installs this directory at `/skills/weekly-skill`. Follow `SKILL.md`: discover `/input`, mechanically adapt the actual explicit workorder (or a reviewed native transcription) with `prepare_plan.py`, inspect `workorder_preflight.json`, execute into `/app/output`, then inspect `execution_preflight.json`, the contract, and QA. Only parser encoding/delimiter/format may default from discovery; no unit, sentinel, QC, key, or scientific value is inferred. The generated discovery template is review-required and must never be executed unchanged.

## Outputs

| Artifact | Meaning |
|---|---|
| `result.json` | Original case id and all original top-level output-contract fields, honest status, sources, artifacts, errors, uncertainties, review queue, QA |
| `cleaned/*.csv` | Final tables with canonical values and no inferred replacements |
| `change_ledger.json/.csv` | Cell/row provenance: original, action, result, rule, reason, source location |
| `row_lineage.csv` | Original source row to cleaned output row mapping |
| `quality_report.json` | Field blanks and action/row counts derived by rereading final CSVs and ledger |
| `manual_review.json` | Grouped unresolved anomalies requiring human confirmation |
| `qa.json` | Structural and consistency checks; not certification of scientific judgment |
| `report.md`, `run.log` | Human summary and actual deterministic run stages/environment |

## Tests

```bash
python3 -B tests/test_pipeline.py
python3 -B tests/test_workorder_preflight.py
python3 -B scripts/validate_submission.py
```

The three unchanged v1 regression tests cover discovery, contract preservation, sentinel/zero/QC behavior, exact Decimal conversion, unknown units, invalid numbers, exact duplicates, conflicting duplicates, output-derived reports, review queues, and byte-identical repeated runs. Six v2 tests add explicit-schema/native equivalence, rule-inventory and contract coverage, misspelled/incomplete rule rejection, no inference for omitted scientific rules, input immutability on blocked runs, and deterministic adaptation/execution.

## Scope and known limits

- Direct tabular execution remains CSV/TSV with strict UTF-8/UTF-16/GB18030 discovery. PDF/Office must first be extracted with real tools and manually inspected. JSON records, SQLite, and cross-table entity resolution are not executed; v2 adds no data-format support.
- The adapter directly recognizes only `evidence-preserving-workorder/v1` JSON and the native plan schema. Other workorders require an explicit, reviewed transcription; preflight cannot prove that a human transcription captured every scientific obligation.
- Header, encoding, unit, and text repairs require explicit mappings. There is no automatic mojibake guesser, fuzzy matching, distribution-based outlier rule, or automatic imputation.
- Exact duplicates can be dropped only when authorized. Same-key conflicts default to retain-and-review; this can intentionally leave duplicate keys in the cleaned table.
- Common output-contract artifact aliases are structural conveniences. Arbitrary scientific fields require case-specific, evidence-backed `contract_values`; unresolved fields remain null/partial.
- Use a fresh output directory after changing source selection to avoid stale files from an earlier plan. Very wide/large tables create correspondingly large cell ledgers; no streaming or database backend is included.
- QA consistency does not prove that a dictionary, unit factor, QC bound, or human semantic choice is scientifically correct.

## License and provenance

MIT; see `LICENSE`. Third-party projects were studied for design ideas only and are not bundled. See `NOTICE.md`, `docs/architecture.md`, and `CHANGELOG.md`.
