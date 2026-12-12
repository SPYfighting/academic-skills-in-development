---
name: redundant-defensive-editor
description: Edit a complete scientific discussion into a direct, evidence-bound final version. Use when a manuscript, research record, and editorial instructions are supplied; removes unsupported doubts and repetitive defensive wording while preserving necessary limitations, negative results, design boundaries, numbers, units, comparisons, author recommendations, and locked text. Produces the complete revised discussion, a change log with material anchors, and result.json.
---

# Redundant Defensive Expression Editor

Produce the complete revised discussion itself. Do not stop at a plan, critique, diff, or source table.

## Evidence rules

1. Use only the supplied manuscript, research record, editorial requirements, case instructions, and output contract.
2. Preserve every necessary scientific qualifier: nonrandomized design, negative results, reported limitations, comparator, population, conditions, causal versus associative wording, author recommendations, and locked text.
3. Remove only unsupported doubts, universal-claim prebuttals, repeated vague retreats, and generic defensive padding.
4. Never change numbers, units, symbols, comparison direction, evidence strength, or authorized scope to make the prose shorter.
5. Zero changes is valid when the original is already appropriate.

## Workflow

1. Run `python3 scripts/finalize.py inspect --case /input/case.json --materials /input/materials` to list the real inputs and hashes.
2. Read the complete original manuscript, research record, and editorial requirements. Identify the authorized editing scope and protected spans before editing.
3. Write the complete revised discussion to `/app/work/revised.md`. Keep paragraph order and terminology unless the editorial instructions explicitly authorize restructuring.
4. Write `/app/work/changes.md` with the major changes and the exact material anchor supporting each change. If no change is needed, state that explicitly.
5. Run:

   ```bash
   python3 scripts/finalize.py build \
     --case /input/case.json \
     --materials /input/materials \
     --revised /app/work/revised.md \
     --changes /app/work/changes.md \
     --output /app/output
   ```

6. Read `/app/output/result.json` and `/app/output/qa.json`. The final response must contain the complete body from `/app/output/revised.md`, not only a summary.

## Output contract

- `/app/output/revised.md`: complete editable revised discussion.
- `/app/output/changes.md`: major changes and material anchors.
- `/app/output/result.json`: `case_id`, `result.text`, `evidence`, `status`, `uncertainties`, and any additional fields required by the real case contract.
- `/app/output/qa.json`: input/output hashes and honest completion status.

## Failure handling

- If essential materials are missing or unreadable, write a partial result that names the missing material; do not invent a revision.
- If the original manuscript path cannot be identified safely, still preserve the complete revised text and record the uncertainty.
- Save partial work early. Never present an incomplete revision as complete.
- Do not claim official scores, hidden-case results, or checks that were not run.
