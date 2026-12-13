# Graph-first relationship editor v1.2.0

A text-only Skill package for correcting arrow endpoints/directions and re-laying out an existing scientific relationship diagram while preserving every supplied node, label, and relation.

## Quick start

1. Place the case at `/input/case.json` and its materials under `/input`.
2. Run:

   ```bash
   SKILL_DIR=/skills/weekly-skill
   if [ ! -f "$SKILL_DIR/scripts/graph_skill.py" ]; then
     SKILL_DIR=/app/submission
   fi
   python3 "$SKILL_DIR/scripts/graph_skill.py" prepare --case /input/case.json --input-dir /input --work-dir /app/work
   ```

3. Read `generation_request.json` and call the real Harness image-generation/edit tool. Do not use the local mock in an official run.
4. Save the returned image, inspect every node/edge, and write `visual_review.json` and `modification_notes.md`.
5. Run:

   ```bash
   SKILL_DIR=/skills/weekly-skill
   if [ ! -f "$SKILL_DIR/scripts/graph_skill.py" ]; then
     SKILL_DIR=/app/submission
   fi
   python3 "$SKILL_DIR/scripts/graph_skill.py" validate --case /input/case.json \
     --manifest /app/output/graph_manifest.json --layout /app/output/layout_plan.json \
     --output-dir /app/output --image /app/output/<actual-image> \
     --visual-review /app/output/visual_review.json
   ```

6. Supply any unrecognised mandatory result fields with `--field`. Missing fields are explicitly null and partial; dotted fields are nested and authoritative generated fields cannot be overridden.

`layout_plan.json` assigns canvas-bounded, node-avoiding routes for self-loops, multihop, feedback, same-level, and parallel edges, plus shared label positions/bounding boxes. Every route is explicitly bound to `source_port` and `target_port` on the original source/target nodes; port side/offset can be resolved against changed node geometry with `graph_geometry.synchronize_ports`, and validation rejects stale or detached endpoints. Label-only moves do not change ports. Bidirectional start markers are reversed. Label-overlap warnings do not block QA but still require visual review.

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
