# Evidence-Preserving Data Cleaning Skill

A deterministic Python Skill for **published aggregate-table transcriptions with explicit storage/encoding faults**. It follows the supplied data dictionary, per-metric unit/QC rules, and cleaning workorder. It does not treat the input as raw experiments, infer population statistics, impute missing/invalid source values, or depend on a gold-answer file.

## What it adds

- Read-only discovery of `case_id`, nested `output_contract`, file hashes, encodings, delimiters, schemas, and candidate tables.
- Explicit header/text encoding mappings, field semantics, sentinels, Decimal unit conversion, per-key QC, and real-key duplicate handling.
- Original-value → action → result evidence for every changed/invalid cell and dropped/candidate row.
- Source snapshots, row lineage, human-review queue, and a quality report recomputed from final outputs.
- Contract-preserving `result.json` plus QA for no-imputation policy, unchanged inputs, final cell/ledger agreement, row reconciliation, report recomputation, and artifact presence.
- Additive `delivery_audit.json`: post-run contract-resolution and artifact existence/hash inventory. It is record-only, never changes result status or exit status, and never repairs a value.
- Contract-preserving runner-level failures: the early exception path uses the same result builder as normal execution, preserving `case_id`, `status: "error"`, structural fields, and original contract keys instead of overwriting colliding keys with null. Unknown scientific values remain null and unresolved.

## Requirements

Python 3.9+; standard library only. No installation, network access, credentials, pandas, Java, or external service is required. The code is UTF-8 text and does not modify input files.

## Quick start: shipped synthetic example

From this directory:

```bash
python3 -B scripts/discover.py \
  --input examples/minimal_case --work /tmp/evidence-cleaning-work

python3 -B scripts/clean.py \
  --input examples/minimal_case \
  --work /tmp/evidence-cleaning-work \
  --output /tmp/evidence-cleaning-output \
  --plan examples/minimal_case/cleaning_workorder.json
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

The evaluator normally installs this directory at `/skills/weekly-skill`. Follow `SKILL.md`: discover `/input`, review and compile the real workorder into `/app/work/cleaning_plan.json`, execute into `/app/output`, then inspect the contract and QA. The generated discovery template is review-required and must never be executed unchanged.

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
| `delivery_audit.json` | Additive post-run record of contract resolution, artifact existence, sizes, and SHA-256; record-only and non-blocking |

## Tests

```bash
python3 -B tests/test_pipeline.py
python3 -B tests/test_delivery_audit.py
python3 -B tests/test_early_failure_contract.py
python3 -B scripts/validate_submission.py
```

Tests cover discovery, contract preservation, sentinel/zero/QC behavior, exact Decimal conversion, unknown units, invalid numbers, exact duplicates, conflicting duplicates, output-derived reports, review queues, and byte-identical repeated runs. The audit tests compare every v1 output hash on the same input, verify the sole additive audit file, and prove a missing artifact is recorded with exit 0 without changing `result.json`, QA, or cleaned data. The v4 tests additionally reproduce the v3 early-failure status-null defect, verify error-result/audit agreement and non-fabrication, repeat the failure deterministically, and compare every legal v3/v4 output hash.

## Scope and known limits

- Direct tabular execution supports CSV/TSV with strict UTF-8/UTF-16/GB18030 discovery. PDF/Office must first be extracted with real tools and manually inspected. JSON records, SQLite, and cross-table entity resolution are not executed by this baseline.
- Header, encoding, unit, and text repairs require explicit mappings. There is no automatic mojibake guesser, fuzzy matching, distribution-based outlier rule, or automatic imputation.
- Exact duplicates can be dropped only when authorized. Same-key conflicts default to retain-and-review; this can intentionally leave duplicate keys in the cleaned table.
- Common output-contract artifact aliases are structural conveniences. Arbitrary scientific fields require case-specific, evidence-backed `contract_values`; unresolved fields remain null/partial.
- Use a fresh output directory after changing source selection to avoid stale files from an earlier plan. Very wide/large tables create correspondingly large cell ledgers; no streaming or database backend is included.
- QA consistency does not prove that a dictionary, unit factor, QC bound, or human semantic choice is scientifically correct.
- The delivery audit observes only contract presence/resolution and referenced artifact existence/hashes. It does not repair missing outputs, validate arbitrary unreferenced files, or certify scientific correctness; its best-effort write failure is not a cleaning failure.
- If `case.json` itself is absent or unreadable, its contract and case identity cannot be recovered; the early result honestly uses `unknown_case` and records the no-contract condition. The v4 fix preserves only information actually discovered before a runner-level failure and does not create missing core artifacts.

## License and provenance

MIT; see `LICENSE`. Third-party projects were studied for design ideas only and are not bundled. See `NOTICE.md`, `docs/architecture.md`, and `CHANGELOG.md`.
