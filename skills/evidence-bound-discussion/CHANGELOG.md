# Changelog

## 2.0.0 — 2026-12-09

Second submission candidate; prepared and tested locally, not submitted to the platform.

- Scoped variable: accurate handling of the real output-contract source and resulting delivery status.
- Fixed the v1 behavior that classified the absence of an inline `output_contract` as an unresolved uncertainty even when `common/output-requirements.md` had been discovered and read into `task_files`.
- Added `output_contract_documentation` and informational `discovery_notes`; preserved `discovery_warnings` for genuinely unresolved discovery problems.
- Preserved the failure behavior when neither a structured contract nor the common document exists: explicit warning and `status=partial`.
- Kept source triage, model-authored scientific drafting, claim/evidence validation, word counting, defensive-expression scanning and required artifacts unchanged.
- Validation: the unchanged v1 suite passed against both v1 and v2 (13 commands and 6 assertion groups per run). Common-contract English/Chinese A/B plus the missing-contract fault path passed (15 commands, 3 assertion groups). v1 reproduced `partial`; v2 produced `success` with identical prose and evidence when the common document existed.
- No official C01—C03 run, official DeepSeek Harness run or v2 score is claimed.

## 1.0.0 — 2026-12-09

- Initial evidence-bound discussion Skill: source-layer triage, proposition-level verbatim evidence registry, semantic review protocol, deterministic word/artifact checks and editable `discussion.md` delivery.
- First platform attempt `152495`: 67/100. Harbor supplied only the generic summary `Received and graded in full. Solid — refine for a more complete and rigorous solution.`; no rubric-level failure cause was available.
- Local validation used synthetic English/Chinese cases and over-length, malformed-JSON and non-verbatim-evidence failure paths; no official fixed-case result was claimed.
