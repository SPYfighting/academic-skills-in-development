# Evidence-Bound Discussion

A loadable text Skill for drafting a complete scientific discussion from research records and a source-labelled outline while preventing unsupported defensive writing.

## What it does

- separates established facts, unverified questions and future recommendations;
- binds each written claim to a source ID and verbatim quote;
- preserves real design boundaries, null findings and calibrated uncertainty;
- discourages vague caveats, hedge stacking and repeated disclaimers;
- writes an editable `discussion.md` and a contract-aware `result.json`.

The model writes and reviews the science. The Python helper only discovers inputs, registers model-authored prose, counts words, checks source spans and artifacts, scans lexical risks, and assembles outputs. It does **not** generate or certify scientific writing.

## Installation

Copy this directory to the host's Skill location. Harbor installs it at `/skills/weekly-skill`; the submission entry point is `SKILL.md`. Python 3.8+ and its standard library are sufficient. No network, API key, model SDK or third-party package is needed.

## Quick start

```bash
python3 /skills/weekly-skill/scripts/discussion_tool.py discover /input/case.json \
  --input-root /input --work /app/work --out /app/output
```

Read `/app/work/context.json` and all task files it lists. Draft `/app/work/discussion.md` from the supplied records and outline. Create `/app/work/registry.json` using the schema in `SKILL.md` and `references/contract.md`, then run:

```bash
python3 /skills/weekly-skill/scripts/discussion_tool.py register \
  --registry /app/work/registry.json --work /app/work
python3 /skills/weekly-skill/scripts/discussion_tool.py check \
  --work /app/work --out /app/output
```

For another installation root, replace `/skills/weekly-skill` with the actual Skill directory. If the case file is named `input.json` or nested under `/input`, omit the positional path and allow discovery; ambiguous multiple cases require an explicit path.

## Outputs

- `discussion.md`: only the full discussion body, ready to edit;
- `result.json`: `case_id`, `result`, `evidence`, `status`, `uncertainties`, claim/source mappings, word counts, the actual contract-required artifact manifest and run QA.

The prose does not contain evidence tables, paragraph IDs or self-assessment. Those remain in the run record. If the supplied contract names additional result fields or artifacts, follow that contract before the final check.

### Contract-source handling

Version 2.0.0 keeps the v1 scientific-writing workflow unchanged and fixes one delivery-status issue. When no inline/JSON `output_contract` exists but discovery finds `common/output-requirements.md`, the model must read that full document in `context.task_files`. The helper records its path in `output_contract_documentation` and treats it as a real contract source, not an unresolved uncertainty. A complete conforming run can therefore be `success` rather than being forced to `partial` solely because the contract lives in `common/`. If neither contract form is present, the explicit discovery warning and `partial` status remain.

### Artifact-manifest completeness

Version 3.0.0 preserves the v2 contract-source fix and changes only the `result.artifacts` manifest. The v2 helper checked additional files named by `required_artifacts`/`required_files` but hard-coded the manifest to `discussion.md` and `result.json`. Version 3.0.0 records every contract-required artifact actually present at the final check, including additional files. If an additional required artifact is absent, `check` still exits 2 with `status=failed`, and the missing file is not falsely listed as delivered. Scientific prose, evidence bindings, word counting, source triage and defensive-expression rules are unchanged.

### Required result-field completeness

Version 4.0.0 preserves both earlier contract fixes and changes only validation of explicitly declared `output_contract.required_result_fields`. The v3 helper accepted additional fields through `registry.result_extra` but never checked this contract list, so a run could be `success` with a declared field absent. Version 4.0.0 checks the assembled `result` after combining standard fields and `result_extra`: every declared field must be present, otherwise `check` reports the missing names, exits 2 and sets `status=failed`. A supplied field leaves prose, evidence, word counts and the artifact manifest unchanged. This is a presence check, not a semantic validation of the field's value.

## Local synthetic example

`examples/minimal_case/` contains input only, not a formal answer. To inspect discovery without creating a submission answer:

```bash
python3 scripts/discussion_tool.py discover examples/minimal_case/case.json \
  --input-root examples/minimal_case --work /tmp/evidence-discussion-work \
  --out /tmp/evidence-discussion-output
```

A model/author must then write the discussion and evidence registry. The helper will not do so.

## Self-check and limitations

Validate the submission package:

```bash
python3 scripts/discussion_tool.py package-check --root .
```

The helper recognizes common machine-readable word-range keys. Prose-only requirements still require the model's interpretation. Lexical defensive-writing warnings have false positives and false negatives; necessary qualifiers must not be deleted just to clear a warning. A clean run does not prove factual fidelity, causal validity or completeness. Missing records and contradictions require an honest partial/failed status rather than reconstruction from general knowledge.

See `NOTICE.md` for conceptual references and reuse boundaries, and `SUBMISSION.md` for task fit and actual validation.
