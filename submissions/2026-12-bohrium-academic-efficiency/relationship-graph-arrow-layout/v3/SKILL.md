---
name: graph-first-relationship-editor
description: "Correct arrow endpoints/directions and re-layout an existing scientific relationship diagram from an authoritative node/edge list while preserving every label and relation. Use when a Harness Agent must call the real image-generation/edit tool, inspect the returned image edge by edge, and deliver the modified image, notes, QA, and a case-compliant result.json. Not for inventing scientific relationships or returning prompt advice without an image."
---

# Graph-first relationship editor

Produce an actual modified image. The graph manifest, layout plan, model call, visual review, notes, QA, and `result.json` are separate deliverables; none substitutes for another.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, every supplied image, and `environment/resources.yaml` when present.
- Work in `/app/work`; write final artifacts under `/app/output`.
- `SKILL_DIR` is resolved explicitly as `/skills/weekly-skill`, with `/app/submission` fallback in every new shell.
- Scripts use only the Python 3 standard library.
- Never run `mock-render` in an official Harness case. It exists only for local synthetic implementation tests.

## Non-negotiable gates

1. **Input is authoritative.** Nodes, exact labels, edges, source/target, arrow type, meaning, target orientation, and allowed edits come from the case. Do not infer new science.
2. **Preserve content.** Do not delete a node, label, or relation to make the layout fit.
3. **Actually call the image tool.** Resolve the real Harness image-generation/edit tool and call it with the source image and graph contract. A prompt or deterministic mock is not an official model call.
4. **Use the returned image.** Inspect the actual returned file; do not mark success from a tool request alone.
5. **Review every edge.** Confirm source, target, arrow type, and label against the manifest, then confirm every node label and the target orientation. The rendered start/end must touch the declared source/target ports on those same nodes.
6. **Truthful status.** Missing tools, unresolved visual errors, or contract gaps produce `partial`/`failed` with explicit limits.

## Procedure

### 0. Resolve the installed Skill in every shell

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/graph_skill.py" ]; then
  SKILL_DIR=/app/submission
fi
test -f "$SKILL_DIR/scripts/graph_skill.py"
```

### 1. Prepare the graph contract

```bash
python3 "$SKILL_DIR/scripts/graph_skill.py" prepare \
  --case /input/case.json --input-dir /input --work-dir /app/work
```

Read `/app/work/case_profile.json`, `graph_manifest.json`, `layout_plan.json`, `generation_prompt.md`, and `generation_request.json`. If automatic extraction misses a case-specific wrapper, adapt only the extraction to the actual input; never change the scientific relation values.

Before any model call, verify:

- node IDs and labels are unique and complete;
- every edge endpoint exists;
- every edge has the input arrow type and meaning/label;
- target orientation and allowed modifications are recorded;
- the source image path is real.

The layout plan carries `route_kind`, nondegenerate `points`, a shared `label_position`/`label_bbox`, and explicit `source_port`/`target_port` objects. Each port has a stable ID, the original endpoint node ID, a side, a normalized offset, and current x/y coordinates. The first/last route point must equal the corresponding port. After any node move/resize, rerun `prepare` (preferred) or resolve every incident port from its side/offset against the new node geometry and update the route endpoint with `graph_geometry.synchronize_ports`; then rerun geometry review. Never silently repair a stale output during validation. Moving a label does not alter ports.

Self-loops must remain visible loops between distinct ports with distinct start/end tangents; multihop, feedback, same-level, and parallel edges use their assigned canvas-bounded channel instead of crossing intermediate nodes. Bidirectional edges need arrowheads facing both endpoint nodes (a reversed start marker). Fixed canvases are never enlarged; if no node-avoiding route exists, record failure rather than clipping or reverting to a crossing route. Label-overlap warnings are non-blocking but require actual visual review.

### 2. Call the real image tool

Read `references/model-call.md`. Give the tool:

- the actual source image;
- the complete `graph_manifest.json`;
- the target orientation and `layout_plan.json`;
- exact labels, edge IDs, endpoints, arrow types, and edge labels;
- the allowed modification scope;
- an instruction to return one complete modified image.

Save the returned image to the path in `generation_request.json` (or the exact path required by `output_contract`). Record the real tool name, model if reported, request id if reported, and any fallback in `/app/work/generation_runs.json`. Do not invent these values.

### 3. Inspect and record visual review

Open the returned image. Check every node and every edge against the manifest. Write `/app/output/visual_review.json`:

```json
{
  "synthetic": false,
  "reviewer": "harness-agent",
  "status": "passed",
  "node_ids": ["actual", "ids"],
  "edge_ids": ["actual", "ids"],
  "notes": "What was visually checked and any remaining issue."
}
```

If any edge is wrong, make a targeted repair call within budget and review again. If the image tool is unavailable, keep honest partial work and record the failure; do not use the mock renderer.

### 4. Assemble notes and validate

Copy the manifest and layout to the output, then write `/app/output/modification_notes.md` with the actual changes and unresolved limits.

```bash
cp /app/work/graph_manifest.json /app/output/graph_manifest.json
cp /app/work/layout_plan.json /app/output/layout_plan.json

python3 "$SKILL_DIR/scripts/graph_skill.py" validate \
  --case /input/case.json \
  --manifest /app/output/graph_manifest.json \
  --layout /app/output/layout_plan.json \
  --output-dir /app/output \
  --image /app/output/<actual-image-file> \
  --visual-review /app/output/visual_review.json
```

For mandatory `result.json` fields not recognized by the validator, add truthful values with `--field 'field_name={"actual":"value"}'`. Exact artifact paths in `output_contract` are authoritative. The validator writes `qa.json` and `result.json`; it does not replace visual review.

### 5. Final check

Confirm:

- the modified image exists, is nonempty, and opens;
- all node/edge IDs and exact labels match the manifest;
- every route start/end equals the declared port on the original source/target node, with no stale coordinates or isolated endpoints;
- arrow directions match the input: one-way end marker at the target; bidirectional markers face both endpoint nodes;
- target orientation is satisfied;
- no label/arrow overlap or edge clipping is visible;
- `modification_notes.md`, `visual_review.json`, `qa.json`, and `result.json` exist;
- every mandatory `output_contract` field is present and truthful.

Only set `status: success` when the real image tool ran, visual review passed, QA passed, and no material limitation remains. Otherwise keep `partial` or `failed`.

## Dependency-free synthetic preflight smoke

This uses the packaged mock only for local implementation verification; it is not an official model call or formal case output.

```bash
# preflight-smoke
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/graph_skill.py" ]; then
  SKILL_DIR=/app/submission
fi
python3 "$SKILL_DIR/scripts/graph_skill.py" prepare \
  --case /input/minimal_case/case.json --input-dir /input/minimal_case --work-dir /tmp/work_test/work
python3 "$SKILL_DIR/scripts/graph_skill.py" mock-render \
  --manifest /tmp/work_test/work/graph_manifest.json --layout /tmp/work_test/work/layout_plan.json --output-dir /tmp/work_test/output
python3 "$SKILL_DIR/scripts/graph_skill.py" validate \
  --case /input/minimal_case/case.json --manifest /tmp/work_test/output/graph_manifest.json \
  --layout /tmp/work_test/output/layout_plan.json --output-dir /tmp/work_test/output \
  --field 'custom_required_field={"value":"synthetic-smoke"}'
python3 -c 'import json; from pathlib import Path; p=Path("/tmp/work_test/output"); d=json.loads((p/"result.json").read_text(encoding="utf-8")); q=json.loads((p/"qa.json").read_text(encoding="utf-8")); assert d["case_id"]=="synthetic-minimal-001"; assert d["status"]=="partial"; assert q["checks"]["layout_geometry"] is True; assert len(d["outputs"])>=5'
```

## Failure handling

| Condition | Required action |
|---|---|
| No usable image tool | Record the exact limitation; do not claim a model call or use the mock. |
| Wrong endpoint/direction | Reject the draft semantically and make a targeted repair call if budget allows. |
| Missing/duplicated node or relation | Restore from the manifest; deletion is never a layout fix. |
| Label changed or unreadable | Preserve the exact input string and regenerate/repair. |
| Target orientation not met | Re-layout and regenerate; do not crop away content. |
| Output contract field unknown | Supply a truthful `--field` value or mark partial with the missing field. |
| QA/contract failure | Fix and rerun; never hand-edit `qa.json` to force a pass. |

## Package resources

- `scripts/graph_skill.py`: case preparation, local mock, output validation, result assembly.
- `scripts/graph_geometry.py`: deterministic canvas-bounded routes, source/target port binding and synchronization, detached/stale endpoint checks, node-avoidance checks, label positions, and non-blocking overlap warnings.
- `scripts/contract.py`: case id, artifact, and dynamic result-contract helpers.
- `scripts/package_qa.py`: text-package, frontmatter, size, path, credential, and cache audit.
- `schemas/graph-manifest.schema.json`: canonical node/edge manifest.
- `references/model-call.md`: real-tool discovery and provenance rules.
- `references/qa-checklist.md`: semantic and visual review checklist.
- `examples/minimal_case/`: synthetic input example only; not a formal case or answer.
