# Changelog

## 4.0.0 — 2026-12-10

Fourth directed-optimization candidate; prepared and tested locally, not submitted to the platform.

- Scoped variable: presence of fields explicitly declared in `output_contract.required_result_fields` after standard fields and `registry.result_extra` are assembled.
- Reproduced the v3 gap with a synthetic `delivery_summary`: v3 returned `success` with zero QA errors even though the declared field was absent. v4 reports the missing field, exits 2 and sets `status=failed`.
- The positive A/B supplies `delivery_summary` through `result_extra`; v3 and v4 both succeed with byte-identical `discussion.md`, the same complete result body and evidence, a 71-word count and the same two-file artifact manifest.
- Preserved v2's common-output-contract status behavior and v3's complete, truthful `result.artifacts` behavior. Scientific drafting, evidence validation, word counting, defensive-expression scanning and artifact discovery/checking are unchanged.
- Validation: the unchanged v1 representative suite passed against v1, v2, v3 and v4 (52 commands, 24 assertion groups). The common-contract suite passed against v2, v3 and v4 (45 commands, 9 assertion groups). The inherited artifact-manifest A/B passed against v3 and v4 (24 commands, 8 assertion groups). The new required-result-field A/B passed 12 commands and 4 assertion groups: 133 functional helper commands and 45 assertion groups in total, excluding separate syntax and package audits.
- v3 attempt `153155` scored **74.0/100**, +1.3333 over v2, and is the current champion. Its generic Harbor summary has no rubric-level details. No official fixed-case local run, platform submission or v4 score is claimed.

## 3.0.0 — 2026-12-10

Third platform submission, attempt `153155`; scored **74.0/100** (+1.3333 over v2), current champion.

- Scoped variable: completeness and truthfulness of `result.artifacts` when the contract names additional required artifacts.
- Reproduced the v2 gap with a synthetic `delivery_note.txt`: the file existed and the run was `success`, but v2 still hard-coded the manifest to only `discussion.md` and `result.json`.
- v3 now lists every contract-required artifact actually present at the final check. A missing additional artifact still causes exit 2 and `status=failed`, and is not listed as delivered.
- Preserved v2's common-output-contract fix, source triage, scientific drafting, evidence validation, word counting, defensive-expression scanning and required-artifact checks.
- Validation: the unchanged v1 representative suite passed against v1, v2 and v3 (13 commands and 6 assertion groups each). The common-contract suite passed against v2 and v3 (15 commands and 3 assertion groups each). The new artifact-manifest A/B passed 12 commands and 4 assertion groups: 81 functional helper commands and 28 assertion groups in total, excluding separate syntax and package audits.
- v3 attempt `153155` scored 74.0/100, +1.3333 over v2; its generic Harbor summary has no rubric-level details. No official fixed-case local run is claimed; the platform score is not a locally reproduced benchmark.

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
