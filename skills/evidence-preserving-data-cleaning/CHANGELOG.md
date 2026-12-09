# Changelog

## research-cleaning-v2.0.0 — 2026-12-09

- Single-variable candidate: explicit workorder/schema adaptation plus mandatory execution preflight; statistical and scientific cleaning rules are unchanged.
- Added `prepare_plan.py` for mechanical `tables`/`columns`/`duplicate_rules` adaptation. Only parser format/encoding/delimiter may default from discovery; units, sentinels, QC, keys, and scientific values are never inferred.
- Unknown or misspelled rule keys, incomplete units, absent columns, invalid duplicate keys, and unknown original-contract mappings now block execution before snapshots or cleaned tables. Failed readaptation invalidates any previous generated plan. Both adapter and direct cleaner paths write deterministic preflight reports.
- Preserved declared field/column order during adaptation and contract-preserving `error` status on preflight failure.
- Added six passing positive/negative tests. The unchanged three v1 end-to-end regressions also pass; native and adapted runs are byte-equivalent, and repeated adaptation/execution is deterministic.
- Local candidate only: no platform submission, dry-run, git operation, formal case output, or claimed v2 score. No JSON-record/SQLite/PDF data-source support was added.

## research-cleaning-v1.0.0 — 2026-12-09

- Initial local baseline for explicit revision2 aggregate-transcription cleaning.
- Added read-only case/output-contract discovery and review-required plan generation.
- Added deterministic standard-library CSV/TSV cleaning with explicit semantics, sentinels, encoding maps, Decimal units, per-metric QC, and real-key duplicates.
- Added original snapshots, original-action-result ledgers, row lineage, output-derived quality reports, manual review, contract-preserving results, and seven QA checks.
- Added synthetic fault example and three passing end-to-end tests, including byte-deterministic repeated execution.
- Submitted as attempt `152497`: 71/100, `scoreIsFinal=true`, Harbor provided only the generic summary and no component scores. No loss cause is inferred from that summary. No formal case output is bundled.
