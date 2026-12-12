---
name: localized-image-version-editor
description: "Edit only the requested object or region of a scientific image with the real Harness image tool while preserving protected content and confirmed earlier edits. Use when each round specifies a base-image version: verify required versus actually loaded version before editing, fail honestly on mismatch, publish immutable versions, inspect before/after images, and build a case-compliant dynamic result.json. Not for advice-only responses, invented science, or G04 group translation/layout."
---

# Localized image version editor

Produce an actual edited image. The local target/protection plan, real image-tool call, returned image, immutable version chain, before/after comparison, visual review, and dynamic `result.json` are separate requirements; none substitutes for another.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, all supplied images/assets, and `environment/resources.yaml` when present. The case and its `output_contract` are authoritative.
- Work in `/app/work`; deliver under `/app/output`. Use only Python 3 standard-library scripts from this package.
- Resolve `SKILL_DIR` in **every new shell** as `/skills/weekly-skill`, falling back to `/app/submission` if the script is absent.
- The only v1 addition over the record-only v0 is the enforced required-base versus actual-loaded source gate. Local targets, protection, real-tool workflow, immutable versions, comparisons, review, and dynamic result handling remain mandatory.
- Never run `mock-edit` for an official case. It is restricted to explicit synthetic SVG fixtures and always yields `partial`.

## Non-negotiable gates

1. **Verify the source before editing.** Compare the input-required `base_version` with the identity of the image actually loaded. Never populate the latter by copying the former. A mismatch, registered-content mismatch, or duplicate new-version ID stops before any edit or model call.
2. **Honor the local scope.** Record the exact target, modification, replacement asset, protected regions, and prior confirmed features. Do not widen the mask into protected content or redraw the whole image to conceal drift.
3. **Call the real Harness image tool.** Discover the actual tool/schema from the Harness and resources; do not hard-code a guessed API. Supply the actual verified image and local edit contract. A prompt or request manifest is not an image.
4. **Use and inspect the returned image.** Save it as a new candidate, record actual provenance, open it, and compare it with the immutable base. Tool invocation alone does not prove success. Bind the review to the current request-manifest SHA-256, candidate SHA-256/path, base SHA-256/path and all version IDs, and cover every exact protected-region descriptor; stale/fake hashes and empty or incomplete region lists are hard failures.
5. **Publish immutably.** Never overwrite a base or earlier version. A later round must name the intended earlier version explicitly and retain its confirmed features.
6. **Tell the truth.** Missing tools, unreadable images, failed review, missing artifacts, or unresolved contract fields produce `partial`/`failed`, not fabricated success.

## Procedure

### 0. Resolve the installation in every shell

Use this setup before each command group (the smoke block below shows the exact shell form): set `SKILL_DIR=/skills/weekly-skill`; if `$SKILL_DIR/scripts/versioned_image_skill.py` is absent, set `SKILL_DIR=/app/submission`; then test that the script exists.

### 1. Verify the source and prepare the local edit

Run the following as shell commands, replacing versions only with identities established from the case and the image actually loaded:

```text
python3 "$SKILL_DIR/scripts/versioned_image_skill.py" prepare \
  --case /input/case.json --input-dir /input --work-dir /app/work --output-dir /app/output \
  --required-base-version v0 --loaded-version v0 --base-image /input/<actual-base-image> --new-version v1
```

If the case wrapper differs, use `--base-image`, `--required-base-version`, `--loaded-version`, `--new-version`, `--target-element-id`, `--color`, `--attribute`, and repeated `--protect-id` only to express values actually present in the input. Do not invent them. If the required artifact name is fixed, pass `--output-name '<case-required-path>'`.

A successful prepare writes `edit_plan_v1.json`, `generation_request_v1.json`, `generation_prompt_v1.md`, `preflight_v1.json`, and `version_chain.json`. Read them. On `BASE_VERSION_MISMATCH` or `BASE_CONTENT_MISMATCH`, stop: the failed result and preflight record are honest outputs; no candidate or successful image may be claimed.

### 2. Make the real image-tool call

Read `references/model-call.md`. Give the real tool the verified base image, target region/mask, modification, replacement asset if any, protected regions, prior confirmed features, and candidate path from the request. Restrict generation to the target and a minimal non-protected blending band.

After the call, record the returned image and actual tool metadata:

```text
python3 "$SKILL_DIR/scripts/versioned_image_skill.py" record-run \
  --plan /app/work/edit_plan_v1.json --tool-name '<actual-harness-tool>' \
  --candidate /app/work/candidates/v1.<actual-extension> --model '<reported-or-unknown>' \
  --provider-request-id '<reported-or-unknown>' --status succeeded
```

Use `unknown` for unreported metadata. If the call failed, record `failed` and its real error; do not finalize as a successful edit. Do not call the deterministic mock as a fallback.

### 3. Review before/after and finalize

Open the base and returned image. Follow `references/visual-review.md` and write `/app/work/visual_review_v1.json` with actual checks for target modification, protected regions, inherited features, blending, and comparison review. Include the current `request_id`, `request_sha256`, `case_id`, base/candidate absolute paths and SHA-256 values, required/loaded/new versions, and the complete exact `protected_regions` descriptors under `protected_regions_verified`. If defects remain, make a targeted real-tool repair from the same verified base or report failure.

Then run:

```text
python3 "$SKILL_DIR/scripts/versioned_image_skill.py" finalize \
  --case /input/case.json --plan /app/work/edit_plan_v1.json --output-dir /app/output \
  --visual-review /app/work/visual_review_v1.json \
  --field 'case_specific_field={"actual":"runtime value"}'
```

`finalize` copies the base and candidate without overwriting different content, creates a before/after HTML comparison (or accepts an actual `--comparison` artifact), writes modification notes, QA, the immutable chain, and `result.json`. Mandatory dotted fields are supported. Unknown mandatory fields become explicit `null` with limitations unless supplied truthfully; authoritative case/status/artifact/version fields cannot be overridden. Every failed result still contains every mandatory contract field: unavailable image/comparison/version and other values are explicit `null`, never omitted because a field is authoritative.

Exact required paths in `output_contract` take precedence over defaults. Use repeated `--artifact 'DEST=@role'` adapters for generated artifacts, where `@role` is `@image`, `@base` (or `@before`), `@comparison`, `@notes`, `@review`, `@plan`, or `@chain`. For example, `--artifact 'records/original.svg=@base'` and `--artifact 'records/review.json=@review'` publish those generated artifacts at exact nested paths and update result pointers. For any other real artifact, use `--artifact 'DEST=/absolute/or/relative/SOURCE'`; the adapter confines `DEST` to the output directory, copies without replacing different existing bytes, and verifies SHA-256. This generic mechanism also covers modification notes, plans, reviews, chains, and other required text/binary runtime artifacts—not just images/comparisons.

Only the local selftest uses `G03_TEST_RECORD_ONLY_V0=1` for an end-to-end synthetic record-only v0 ablation. It is ignored for non-synthetic cases, is not an official CLI option, and must never be used to bypass the v1 source gate in a real run.

### 4. Continue from the specified earlier version

For a second round, use the same work directory and chain, but the new round's actual case, target, protection, and version IDs. For example, only when `v1` is both required and actually loaded:

```text
python3 "$SKILL_DIR/scripts/versioned_image_skill.py" prepare \
  --case /input/case.json --input-dir /input --work-dir /app/work --output-dir /app/output \
  --required-base-version v1 --loaded-version v1 --base-image /app/output/edited_v1.<actual-extension> --new-version v2
```

Repeat the real tool call, actual visual review, and finalize with the `v2` plan. Confirm the `v1` feature remains in `v2`. If `v0` was loaded while `v1` was required, the gate must stop before editing; do not “repair” by silently choosing another base.

### 5. Final delivery check

Confirm the actual edited image opens, base and prior versions are unchanged, target/protection/inheritance/blending review is complete, comparison and notes exist, the parent chain is `required base -> new version`, and every mandatory `output_contract` artifact/field is present and truthful. Only a non-synthetic real-tool run with actual visual inspection, complete QA, and no unresolved limitation may be `success`.

## Dependency-free synthetic preflight smoke

This is only a local implementation test. Its output is synthetic/partial, not an official model result or formal case answer.

```bash
# preflight-smoke
set -e
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/versioned_image_skill.py" ]; then
  SKILL_DIR=/app/submission
fi
test -f "$SKILL_DIR/scripts/versioned_image_skill.py"
export PYTHONDONTWRITEBYTECODE=1
python3 "$SKILL_DIR/scripts/versioned_image_skill.py" prepare \
  --case /input/minimal_case/case.json --input-dir /input/minimal_case \
  --work-dir /tmp/work_test/work --output-dir /tmp/work_test/output
python3 "$SKILL_DIR/scripts/versioned_image_skill.py" mock-edit \
  --plan /tmp/work_test/work/edit_plan_v1.json
python3 "$SKILL_DIR/scripts/versioned_image_skill.py" finalize \
  --case /input/minimal_case/case.json --plan /tmp/work_test/work/edit_plan_v1.json \
  --output-dir /tmp/work_test/output --field 'custom_required_field={"value":"synthetic-smoke"}'
python3 -c 'import json; from pathlib import Path; p=Path("/tmp/work_test/output"); r=json.loads((p/"result.json").read_text(encoding="utf-8")); q=json.loads((p/"qa.json").read_text(encoding="utf-8")); assert r["case_id"]=="synthetic-localized-001"; assert r["status"]=="partial" and r["synthetic"] is True; assert r["base_version"]==r["loaded_version"]=="v0"; assert q["ok"] is True and q["checks"]["protected_regions"] is True; assert len(r["outputs"])>=9'
```

## Failure handling

| Condition | Required action |
|---|---|
| Required and loaded versions differ | Stop before editing; retain the failed preflight/result. Never auto-select a base. |
| Registered version hash differs | Stop as source-content mismatch; do not relabel content. |
| Target/protection unclear or overlapping | Resolve from the case or fail honestly; do not guess. |
| No usable real image tool | Report the limitation; never substitute mock output or advice. |
| Returned image missing/unreadable | Record failure; do not finalize a success. |
| Protected/non-target/history drift | Reject the candidate, perform a narrow real-tool repair if possible, review again. |
| Required output path/field unknown | Follow the actual contract or leave an explicit partial limitation. |
| Duplicate immutable version | Choose the case-intended new ID only if authorized; never overwrite. |

## Package resources

- `scripts/versioned_image_skill.py`: v1 source gate, plan/request, real-call provenance, synthetic SVG fixture, immutable chain, comparison, QA, and result assembly.
- `scripts/contract.py`: dynamic case ID, safe artifact paths, required fields, and dotted overrides.
- `scripts/package_qa.py`: text-package and release audit.
- `references/`: real image-tool and visual-review contracts.
- `schemas/edit-plan.schema.json`: plan structure.
- `examples/minimal_case/`: explicit synthetic fixture only.
