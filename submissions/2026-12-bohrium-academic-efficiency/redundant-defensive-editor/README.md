# redundant-defensive-editor v1.0.2

An evidence-bound Skill for editing a complete scientific discussion into a direct final version while preserving necessary limitations, negative results, design boundaries, numbers, units, comparisons, author recommendations, and locked text.

## What changed in v1.0.2

The official v1.0.1 attempt `156177` scored 5/100 with the summary that the grader did not find a complete, genuinely-derived solution. v1.0.2 changes one architectural variable: the Skill now performs direct complete editing and lightweight finalization instead of requiring the calling agent to author a complex validation plan.

## Requirements

- Python 3.10+ standard library only.
- A calling agent able to read the supplied case and materials and write `/app/work/revised.md` and `/app/work/changes.md`.
- No network, API key, or personal credential.

## Use

1. Load `SKILL.md`.
2. Inspect inputs with `python3 scripts/finalize.py inspect --case /input/case.json --materials /input/materials`.
3. Read all materials, edit the complete discussion, and write the change log.
4. Run:

   ```bash
   python3 scripts/finalize.py build \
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

The Skill does not invent scientific facts, rewrite beyond the authorized scope, delete necessary qualifiers, or claim official scores. Local synthetic checks verify software behavior only.
