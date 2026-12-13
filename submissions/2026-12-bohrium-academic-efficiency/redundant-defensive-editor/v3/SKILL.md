---
name: redundant-defensive-editor
description: Edit a complete scientific discussion into a direct, evidence-bound final version. Use when a manuscript, research record, and editorial instructions are supplied; removes unsupported doubts and repetitive defensive wording while preserving qualifiers that change causal strength, scope, sample or conditions, statistical uncertainty, noncausal interpretation, or exploratory versus established status. Preserves negative results, numbers, units, comparisons, author recommendations, and locked text. Produces the complete revised discussion, a change log with material anchors, and result.json.
---

# Redundant Defensive Expression Editor

Produce the complete revised discussion itself. Do not stop at a plan, critique, diff, or source table.

Set the installed Skill path once and use it for every script call:

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/SKILL.md" ]; then SKILL_DIR=/app/submission; fi
```

## Evidence rules

1. Use only the supplied manuscript, research record, editorial requirements, case instructions, and output contract.
2. Preserve every necessary scientific qualifier: nonrandomized design, negative results, reported limitations, comparator, population, conditions, causal versus associative wording, author recommendations, and locked text.
3. Remove only unsupported doubts, universal-claim prebuttals, repeated vague retreats, and generic defensive padding. Preserve v2's direct, minimal edits; do not add a general style rewrite.
4. When deleting stacked metadiscourse or repeated defenses, retain qualifiers that change causal strength, applicability, sample or study conditions, statistical uncertainty, correlation-versus-causation, or the boundary between speculation and established findings.
5. Never make a scientific proposition more absolute to reduce AI-like wording or defensive phrasing. Never change numbers, units, symbols, comparison direction, evidence strength, or authorized scope.
6. Distinguish absence of evidence from evidence of absence. Do not turn “not statistically significant,” “not detected,” or “no evidence of association” into “no effect,” “absent,” or a proven null.
7. Zero changes is valid when the original is already appropriate.

## Qualifier conservation test

For each candidate deletion, separate the scientific proposition from commentary about how readers should regard it.

1. Tentatively remove only the redundant metadiscourse. If the remaining proposition keeps the same causal strength, scope, sample/conditions, uncertainty, noncausal meaning, and evidence status, delete the redundant wording.
2. If removal would change any of those meanings, keep the shortest clear qualifier already supported by the materials. Do not substitute a stronger verb or broader claim.
3. For duplicated qualifiers, retain at least one clear, appropriately placed equivalent before deleting a repetition. Do not remove the only “associated with,” “exploratory,” “in this cohort,” “under these conditions,” sample-size statement, confidence interval, or other operative boundary.
4. Prefer keeping “X was associated with Y” over converting it to “X increased Y.” Prefer keeping “the exploratory analysis suggested” over upgrading it to “the study demonstrated.” Keep exact negations and numerical results.

See `references/editing-workflow.md` for complete and differential examples.

## Workflow

1. Inspect the real inputs:

   ```bash
   python3 "$SKILL_DIR/scripts/finalize.py" inspect --case /input/case.json --materials /input/materials
   ```

2. Read the complete original manuscript, research record, editorial requirements, and `references/editing-workflow.md`. Identify the authorized editing scope and protected spans before editing.
3. Edit in two semantic passes: first conserve operative scientific qualifiers; then remove unsupported doubts and repetitive defenses without changing the surviving proposition. Do not use a caution-word blacklist.
4. Write the complete revised discussion to `/app/work/revised.md`. Keep paragraph order and terminology unless the editorial instructions explicitly authorize restructuring.
5. Write `/app/work/changes.md` with the major changes and the exact material anchor supporting each change. For a deletion near a protected qualifier, state which qualifier remains and why. If no change is needed, state that explicitly.
6. Run:

   ```bash
   python3 "$SKILL_DIR/scripts/finalize.py" build \
     --case /input/case.json \
     --materials /input/materials \
     --revised /app/work/revised.md \
     --changes /app/work/changes.md \
     --output /app/output
   ```

7. Read `/app/output/result.json` and `/app/output/qa.json`. The final response must contain the complete body from `/app/output/revised.md`, not only a summary.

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

## Empty-directory package smoke

This checks only the lightweight exporter with a synthetic qualifier-bearing sentence; it is not a scientific editing benchmark.

```bash
# preflight-smoke
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/SKILL.md" ]; then SKILL_DIR=/app/submission; fi
export SKILL_DIR
python3 - <<'PY'
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/app/work/preflight-smoke')
materials = root / 'materials'
materials.mkdir(parents=True, exist_ok=True)
(materials / 'manuscript.md').write_text('In this small exploratory cohort (n = 12), X was associated with Y; the wide 95% CI indicates imprecision.\n', encoding='utf-8')
case = root / 'case.json'
case.write_text(json.dumps({'case_id': 'PREFLIGHT-SYNTH', 'output_contract': {'required_fields': ['case_id', 'result', 'evidence', 'status', 'uncertainties']}}), encoding='utf-8')
revised = root / 'revised.md'
revised.write_text('In this small exploratory cohort (n = 12), X was associated with Y; the wide 95% CI indicates imprecision.\n', encoding='utf-8')
changes = root / 'changes.md'
changes.write_text('No change: manuscript.md#L1 already preserves association, sample size, exploratory status, and statistical uncertainty.\n', encoding='utf-8')
proc = subprocess.run([sys.executable, str(Path(os.environ['SKILL_DIR']) / 'scripts/finalize.py'), 'build', '--case', str(case), '--materials', str(materials), '--revised', str(revised), '--changes', str(changes), '--output', '/app/output'], text=True, capture_output=True, check=False)
print(proc.stdout, end='')
if proc.returncode:
    print(proc.stderr, end='', file=sys.stderr)
    raise SystemExit(proc.returncode)
payload = json.loads(Path('/app/output/result.json').read_text(encoding='utf-8'))
assert payload['status'] == 'success'
assert payload['result']['text'] == revised.read_text(encoding='utf-8')
assert payload['evidence'] and payload['uncertainties'] == []
PY
```
