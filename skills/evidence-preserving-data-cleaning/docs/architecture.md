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
             Agent-reviewed cleaning_plan.json (no guessing)
                              |
                              v
 clean.py: input snapshot -> explicit cell transforms -> duplicate rules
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
                   record-only delivery audit (existence + SHA-256)
                               |
                    unresolved anomalies -> human review
```

## Determinism and evidence

- No random operations, wall-clock timestamps, network calls, or third-party package behavior enter the artifacts.
- Decimal values are constructed from strings. JSON disallows NaN/Infinity. CSV and JSON writers use fixed ordering/newlines; repeated runs on the same plan and environment are byte-identical in the synthetic test.
- The input is hashed and copied to `/app/work/original_snapshot/` before processing. QA hashes the input again. Output paths are generated beneath `/app/output`; input paths cannot be absolute or traverse parents.
- A cell can have multiple events (for example, unit alias then conversion then QC clearing). QA compares the **last** event for each retained cell with the cleaned CSV. Dropped rows are checked through row-level events and lineage rather than treated as missing output.

## Result status and QA

`result.json` begins as an early partial/error checkpoint and is replaced only by artifacts of the current run. The original top-level output-contract keys are added even when null. Status is `error` for execution errors, `partial` for review/unresolved contract/QA gaps, and `ok` only when none remain. A runner-level exception (for example, an unreadable plan after a valid case was loaded) uses the same `build_result` method as normal execution; it therefore preserves `case_id`, `status: "error"`, structural fields, and original contract-key collisions instead of nulling them after construction.

QA covers seven checks: no forbidden imputation action, unchanged inputs, final ledger/cell agreement, report recomputation, row reconciliation, contract completion, and declared artifact existence. It does not compare against hidden provenance or claim scientific correctness.

After QA and the final result are written, `delivery_audit.py` inventories all original contract fields and the core/result-referenced output-relative artifacts, recording existence, byte size, and SHA-256. The audit is best-effort and record-only: missing files or audit failures cannot change the result, QA, or cleaner exit status. It does not invent a replacement or certify scientific correctness.

## Review hotspots

1. Confirm that the Agent removed dictionary/rule tables from candidate sources and used the actual workorder rather than the discovery template.
2. Confirm unit factors and QC bounds per metric and that QC is evaluated in the target unit.
3. Confirm real duplicate keys and whether conflicts are authorized for dropping; the default is review.
4. Confirm any non-artifact contract value has a current-run evidence source. Null plus partial is preferable to a plausible guess.
5. Use fresh output directories after plan changes. Review `manual_review.json` even when structural QA passes.
