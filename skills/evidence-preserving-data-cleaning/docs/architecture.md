# Architecture and review guide

## Data flow

```text
/input/case.json + task.md + dictionary + workorder + transcription CSV/TSV
                              |
                              v
                discover.py (read-only inventory)
          hashes / schemas / case id / raw output contract
                              |
                              v
       prepare_plan.py: explicit schema -> native plan (mechanical only)
                workorder_preflight.json: rule/contract inventory
                              |
                              v
       clean.py execution_preflight.json (blocks before any snapshot)
                              |
                              v
             reviewed cleaning_plan.json (no scientific guessing)
                              |
                              v
          input snapshot -> explicit cell transforms -> duplicate rules
                              |
          +-------------------+--------------------+
          |                   |                    |
   cleaned CSVs       cell/row ledger          row lineage
          |                   |                    |
          +-------------------+--------------------+
                              |
                              v
       reread outputs -> quality report -> QA -> result.json
                              |
                   unresolved anomalies -> human review
```

## Determinism and evidence

- Adaptation changes schema names only and preserves field order. Discovery may supply parser format/encoding/delimiter defaults, never units, sentinels, QC, duplicate keys, or scientific values. Unknown keys fail closed.
- No random operations, wall-clock timestamps, network calls, or third-party package behavior enter the artifacts.
- Decimal values are constructed from strings. JSON disallows NaN/Infinity. CSV and JSON writers use fixed ordering/newlines; repeated runs on the same plan and environment are byte-identical in the synthetic test.
- The input is hashed and copied to `/app/work/original_snapshot/` before processing. QA hashes the input again. Output paths are generated beneath `/app/output`; input paths cannot be absolute or traverse parents.
- A cell can have multiple events (for example, unit alias then conversion then QC clearing). QA compares the **last** event for each retained cell with the cleaned CSV. Dropped rows are checked through row-level events and lineage rather than treated as missing output.

## Result status and QA

Preflight has three report groups: schema/case id, source headers/scientific rule schema, and original output-contract mappings. Failure produces a contract-preserving `error` result and no cleaned table. After preflight, `result.json` begins as an early partial/error checkpoint and is replaced only by artifacts of the current run. The original top-level output-contract keys are added even when null. Status is `error` for execution errors, `partial` for review/unresolved contract/QA gaps, and `ok` only when none remain.

QA covers seven checks: no forbidden imputation action, unchanged inputs, final ledger/cell agreement, report recomputation, row reconciliation, contract completion, and declared artifact existence. It does not compare against hidden provenance or claim scientific correctness.

## Review hotspots

1. Confirm that the Agent removed dictionary/rule tables from candidate sources and used the actual workorder rather than the discovery template.
2. Compare the workorder with preflight field/sentinel/unit/QC/duplicate counts and the original contract-field list. Zero means no explicit rule, never an inferred rule.
3. Confirm unit factors and QC bounds per metric and that QC is evaluated in the target unit.
4. Confirm real duplicate keys and whether conflicts are authorized for dropping; the default is review.
5. Confirm any non-artifact contract value has a current-run evidence source. Null plus partial is preferable to a plausible guess.
6. Use fresh output directories after plan changes. Review `manual_review.json` even when structural QA passes.
