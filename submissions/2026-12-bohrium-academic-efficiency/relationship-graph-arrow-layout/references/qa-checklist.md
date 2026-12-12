# QA checklist

## Semantic gates

- Node ID set equals the input manifest.
- Exact node label strings are preserved.
- Edge ID set equals the input manifest.
- Every edge source and target matches the manifest.
- Every arrow type/direction matches the manifest.
- Bidirectional arrows face both endpoint nodes; a start marker is reversed rather than duplicating the end-marker direction.
- Self-loops have distinct, nonzero start/end segments and remain visible outside the node shape.
- Edge labels/meanings are preserved when supplied.
- No node, label, or relation was deleted to make space.
- No new scientific relationship was added.

## Layout and visual gates

- Target orientation is satisfied.
- Every node and label is inside the canvas.
- Arrowheads/T-bars are visible and touch the intended node.
- Connectors do not pass through labels or unrelated nodes.
- Multihop, feedback, same-level, and parallel edges stay in their assigned lanes inside the canvas; no route point or segment enters a node interior.
- Edge labels use the shared `label_position`/`label_bbox`; overlap warnings remain non-blocking but must be visually resolved or disclosed.
- Labels are readable at final size.
- Crossings are minimized and unambiguous.
- The output image opens and is not blank or cropped.

## Contract gates

- `modification_notes.md` describes actual changes and limits.
- `visual_review.json` lists every node and edge and reflects real inspection.
- `qa.json` errors are empty.
- `result.json` contains `case_id` and every mandatory `output_contract` field.
- Status is `success` only for a real tool run with passed visual/contract checks; synthetic or unresolved runs are `partial`/`failed`.

Automated checks support review; they do not prove scientific meaning or visual quality.
