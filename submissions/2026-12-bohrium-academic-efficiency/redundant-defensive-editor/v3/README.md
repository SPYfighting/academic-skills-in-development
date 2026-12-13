# redundant-defensive-editor v1.0.3

An evidence-bound Skill for editing a complete scientific discussion into a direct final version while preserving necessary limitations, negative results, design boundaries, numbers, units, comparisons, author recommendations, and locked text.

## What changed in v1.0.3

v1.0.2 attempt `156927` is the champion at 71.08/100. v1.0.3 changes one semantic variable: while removing stacked metadiscourse and repeated defensive wording, it explicitly conserves qualifiers that alter causal strength, applicability, sample or study conditions, statistical uncertainty, correlation-versus-causation, and exploratory versus established status. A tentative deletion must leave the scientific proposition unchanged; otherwise the minimum supported qualifier remains.

The v2 direct-editing workflow and `scripts/finalize.py` are retained. No general style objective, automatic rewriting rule, caution-word blacklist, or new hard semantic gate was added. Dual-path script calls and the marked package smoke provide delivery compatibility only.

## Requirements

- Python 3.10+ standard library only.
- A calling agent able to read the supplied case and materials and write `/app/work/revised.md` and `/app/work/changes.md`.
- No network, API key, or personal credential.

## Use

1. Load `SKILL.md`; set `SKILL_DIR=/skills/weekly-skill`, falling back to `/app/submission` when needed.
2. Inspect inputs with `python3 "$SKILL_DIR/scripts/finalize.py" inspect --case /input/case.json --materials /input/materials`.
3. Read all materials and `references/editing-workflow.md`. Conserve operative scientific qualifiers before deleting redundant metadiscourse; edit the complete discussion and write the change log.
4. Run:

   ```bash
   python3 "$SKILL_DIR/scripts/finalize.py" build \
     --case /input/case.json \
     --materials /input/materials \
     --revised /app/work/revised.md \
     --changes /app/work/changes.md \
     --output /app/output
   ```

5. Return the complete body from `/app/output/revised.md`.

## Outputs

- `revised.md`: complete revised discussion.
- `changes.md`: major changes and material anchors.
- `result.json`: `case_id`, `result.text`, evidence, status, uncertainties, and discovered contract fields.
- `qa.json`: hashes and honest completion status.

## Boundaries

The Skill does not invent scientific facts, rewrite beyond the authorized scope, delete necessary qualifiers, or make propositions absolute to reduce AI-like phrasing. Absence of evidence is not evidence of absence. Zero changes remains valid. Local synthetic checks verify fixture assertions and software behavior, not official hidden-case performance. The tag in `GITHUB_URL.txt` is the planned v1.0.3 release identifier until published by the release process.
