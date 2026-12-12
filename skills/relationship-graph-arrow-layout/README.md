# Graph-first relationship editor

A text-only Skill package for correcting arrow endpoints/directions and re-laying out an existing scientific relationship diagram while preserving every supplied node, label, and relation.

## Quick start

1. Place the case at `/input/case.json` and its materials under `/input`.
2. Run:

   ```bash
   python3 scripts/graph_skill.py prepare --case /input/case.json --input-dir /input --work-dir /app/work
   ```

3. Read `generation_request.json` and call the real Harness image-generation/edit tool. Do not use the local mock in an official run.
4. Save the returned image, inspect every node/edge, and write `visual_review.json` and `modification_notes.md`.
5. Run:

   ```bash
   python3 scripts/graph_skill.py validate --case /input/case.json \
     --manifest /app/output/graph_manifest.json --layout /app/output/layout_plan.json \
     --output-dir /app/output --image /app/output/<actual-image> \
     --visual-review /app/output/visual_review.json
   ```

6. Supply any unrecognised mandatory result fields with `--field`.

## Outputs

- Modified image (PNG/SVG or the case-required image format).
- `graph_manifest.json`, `layout_plan.json`.
- `visual_review.json`, `modification_notes.md`.
- `qa.json`, `result.json`.

## Boundaries

- Does not infer new scientific relationships.
- Does not delete nodes/labels/relations to simplify layout.
- Does not claim a model call when only the deterministic mock ran.
- Does not replace human/agent visual review.

## Dependencies

Python 3 standard library only. The official image tool and any renderer are discovered from the runtime; no Node, Graphviz, Mermaid, or third-party Python package is required by the scripts.

## Example

`examples/minimal_case/` is a synthetic input example with intentionally wrong arrows. It is not a formal test case or prepared answer.
