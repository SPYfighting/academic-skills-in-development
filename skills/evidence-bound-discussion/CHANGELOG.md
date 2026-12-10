# Changelog

## 5.0.0 — 2026-12-10

Fifth submission candidate, branched from the v3 champion (74.0/100); v4 (71.0) is archived and not extended.

- Single variable: the defensive-expression pass now works at sentence level with a decision per finding. `defensive_scan` reports every match instead of the first match per paragraph, attaches the flagged sentence, and classifies it as `revise` (redundant or unsupported), `keep` (carries sourced scope, a design detail or an authorized specific next step) or `review` (function-dependent).
- `keep` protects a qualifier from deletion: negative disclaimers and generic limitations become `keep` when the same sentence carries numeric, design, population or comparator evidence. Stacked hedges and stock signposts stay `revise` regardless.
- `config.json` adds `defensive_decision_policy`; `references/defensive-review.md` adds a decision table with English and Chinese contrasts; `SKILL.md` step 4 tells the drafter how to act on each decision.
- No new blocking gate: findings remain QA warnings, exit codes and status semantics are unchanged from v3, and no text is deleted by the helper.
- Reported honestly: this changes drafting guidance and review precision, not the scientific content. The local corpus measures whether protected qualifiers survive and redundant hedges are caught; it cannot show the official fixed cases or a Harbor score.

## 3.0.0 — 2026-12-10

Third submission candidate; prepared and tested locally, not submitted to the platform.

- Scoped variable: completeness and truthfulness of `result.artifacts` when the contract names additional required artifacts.
- Reproduced the v2 gap with a synthetic `delivery_note.txt`: the file existed and the run was `success`, but v2 still hard-coded the manifest to only `discussion.md` and `result.json`.
- v3 now lists every contract-required artifact actually present at the final check. A missing additional artifact still causes exit 2 and `status=failed`, and is not listed as delivered.
- Preserved v2's common-output-contract fix, source triage, scientific drafting, evidence validation, word counting, defensive-expression scanning and required-artifact checks.
- Validation: the unchanged v1 representative suite passed against v1, v2 and v3 (13 commands and 6 assertion groups each). The common-contract suite passed against v2 and v3 (15 commands and 3 assertion groups each). The new artifact-manifest A/B passed 12 commands and 4 assertion groups: 81 functional helper commands and 28 assertion groups in total, excluding separate syntax and package audits.
- v2 attempt `152662` scored 72.6667/100, +5.6667 over v1; its generic Harbor summary has no rubric-level details. No official fixed-case run, platform submission or v3 score is claimed.

## 2.0.0 — 2026-12-09

Second platform submission, attempt `152662`; scored **72.6667/100** (+5.6667 over v1).

- Scoped variable: accurate handling of the real output-contract source and resulting delivery status.
- Fixed the v1 behavior that classified the absence of an inline `output_contract` as an unresolved uncertainty even when `common/output-requirements.md` had been discovered and read into `task_files`.
- Added `output_contract_documentation` and informational `discovery_notes`; preserved `discovery_warnings` for genuinely unresolved discovery problems.
- Preserved the failure behavior when neither a structured contract nor the common document exists: explicit warning and `status=partial`.
- Kept source triage, model-authored scientific drafting, claim/evidence validation, word counting, defensive-expression scanning and required artifacts unchanged.
- Validation: the unchanged v1 suite passed against both v1 and v2 (13 commands and 6 assertion groups per run). Common-contract English/Chinese A/B plus the missing-contract fault path passed (15 commands, 3 assertion groups). v1 reproduced `partial`; v2 produced `success` with identical prose and evidence when the common document existed.
- No official C01—C03 local run or official DeepSeek Harness local run is claimed; the 72.6667 score is the platform result for attempt `152662`, not a locally reproduced benchmark.

## 1.0.0 — 2026-12-09

- Initial evidence-bound discussion Skill: source-layer triage, proposition-level verbatim evidence registry, semantic review protocol, deterministic word/artifact checks and editable `discussion.md` delivery.
- First platform attempt `152495`: 67/100. Harbor supplied only the generic summary `Received and graded in full. Solid — refine for a more complete and rigorous solution.`; no rubric-level failure cause was available.
- Local validation used synthetic English/Chinese cases and over-length, malformed-JSON and non-verbatim-evidence failure paths; no official fixed-case result was claimed.
