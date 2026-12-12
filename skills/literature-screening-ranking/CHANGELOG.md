# Changelog

## 1.1.0 — v2 non-blocking delivery

- Anchored script invocation to `/skills/weekly-skill` with `/app/submission` fallback.
- Preserved partial/failed status while returning 0 after best-available artifacts are written.
- Added run-level uncertainty entries and complete failure-branch JSON/CSV/QA exports.
- Kept assessment validation, duplicate grouping, scores, and ranking unchanged.
- Added an empty-directory, read-only-Skill synthetic smoke contract.

## 1.0.0 — v1 baseline

- Added evidence-bound assessment validation.
- Added full-record conservation and partial-status reporting.
- Added exact-DOI duplicate groups and possible-version review flags.
- Added deterministic scoring, tie groups, ranking, and optional top-k.
- Added output-contract field preservation and JSON/CSV/QA exports.
- Added synthetic self-test coverage; no official score claimed.
