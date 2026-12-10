# Changelog

## research-cleaning-v3.0.0 — 2026-12-10

- Branched from the unchanged v1 champion after v2 scored 69.6667 versus v1's 71.0; the v2 preflight hypothesis was not retained.
- Added one conservative variable: an automatic post-run `delivery_audit.json` containing original-contract resolution and output-relative artifact existence, size, and SHA-256 observations.
- The audit is additive and record-only. It does not gate execution, alter `result.json`/QA/status/exit codes, repair missing artifacts, or change any cleaning, unit, QC, duplicate, statistical, or scientific rule.
- Added positive/negative tests and same-input v1/v3 hash equivalence checks. All original v1 output files remain byte-identical; only `delivery_audit.json` is added.
- Local candidate only: no platform submission, dry-run, git operation, formal-case result, or new benchmark claim.

## research-cleaning-v1.0.0 — 2026-12-09

- Initial local baseline for explicit revision2 aggregate-transcription cleaning.
- Added read-only case/output-contract discovery and review-required plan generation.
- Added deterministic standard-library CSV/TSV cleaning with explicit semantics, sentinels, encoding maps, Decimal units, per-metric QC, and real-key duplicates.
- Added original snapshots, original-action-result ledgers, row lineage, output-derived quality reports, manual review, contract-preserving results, and seven QA checks.
- Added synthetic fault example and three passing end-to-end tests, including byte-deterministic repeated execution.
- No platform attempt, score, dry-run, git push, or formal case output is associated with this version.
