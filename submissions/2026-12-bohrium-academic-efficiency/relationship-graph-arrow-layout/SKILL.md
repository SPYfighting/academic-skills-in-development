---
name: graph-first-relationship-editor
description: "Correct arrow endpoints/directions and re-layout an existing scientific relationship diagram from an authoritative node/edge list while preserving every label and relation. Use when a Harness Agent must call the real image-generation/edit tool, inspect the returned image edge by edge, and deliver the modified image, notes, QA, and a case-compliant result.json. Not for inventing scientific relationships or returning prompt advice without an image."
---

# Graph-first relationship editor

Produce an actual modified image. The graph manifest, layout plan, model call, visual review, notes, QA, and `result.json` are separate deliverables; none substitutes for another.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, every supplied image, and `environment/resources.yaml` when present.
- Work in `/app/work`; write final artifacts under `/app/output`.
- `SKILL_DIR` is the mounted skill directory, normally `/skills/weekly-skill`.
- Scripts use only the Python 3 standard library.
- Never run `mock-render` in an official Harness case. It exists only for local synthetic implementation tests.

## Non-negotiable gates

1. **Input is authoritative.** Nodes, exact labels, edges, source/target, arrow type, meaning, target orientation, and allowed edits come from the case. Do not infer new science.
2. **Preserve content.** Do not delete a node, label, or relation to make the layout fit.
3. **Actually call the image tool.** Resolve the real Harness image-generation/edit tool and call it with the source image and graph contract. A prompt or deterministic mock is not an official model call.
4. **Use the returned image.** Inspect the actual returned file; do not mark success from a tool request alone.
5. **Review every edge.** Confirm source, target, arrow type, and label against the manifest, then confirm every node label and the target orientation.
6. **Truthful status.** Missing tools, unresolved visual errors, or contract gaps produce `partial`/`failed` with explicit limits.

## Procedure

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
- arrow endpoints and directions match the input;
- target orientation is satisfied;
- no label/arrow overlap or edge clipping is visible;
- `modification_notes.md`, `visual_review.json`, `qa.json`, and `result.json` exist;
- every mandatory `output_contract` field is present and truthful.

Only set `status: success` when the real image tool ran, visual review passed, QA passed, and no material limitation remains. Otherwise keep `partial` or `failed`.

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

- `scripts/graph_skill.py`: case preparation, layout plan, local mock, output validation, result assembly.
- `scripts/contract.py`: case id, artifact, and dynamic result-contract helpers.
- `scripts/package_qa.py`: text-package, frontmatter, size, path, credential, and cache audit.
- `schemas/graph-manifest.schema.json`: canonical node/edge manifest.
- `references/model-call.md`: real-tool discovery and provenance rules.
- `references/qa-checklist.md`: semantic and visual review checklist.
- `examples/minimal_case/`: synthetic input example only; not a formal case or answer.
