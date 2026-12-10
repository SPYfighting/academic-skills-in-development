# Mandatory model-call protocol

The Harness Agent, not the deterministic scripts, performs generation. Resolve the actual image tool from the Harness and `environment/resources.yaml`. Tool names and parameters are environment-specific; use the real schema. If a `generate_image`-compatible tool exists, the call is conceptually:

```text
generate_image(
  prompt=<figure-specific prompt below>,
  reference_images=[<every required object asset and confirmed style reference>],
  file_path="/app/work/model/<figure-id>.png",
  detail="fine"
)
```

This is an invocation requirement, not a suggestion to write a prompt. Make the call using the available tool, receive a file, inspect it, and use it in the editable reconstruction. Never fabricate a tool return. If the equivalent tool has different parameters, follow that schema and record the actual tool name.

## Figure-specific prompt template

Fill every bracket from the case and frozen configs; do not leave placeholders in the real call:

```text
Create one scientific figure visual draft for figure [FIGURE ID], operation [restyle|replace|add].
Use only the attached approved object assets for [OBJECT IDS AND EXACT LABELS].
Reuse this series rendering: [RENDER TOKENS, GEOMETRY, ICON RULES].
Apply this exact visual system: palette [TOKENS/HEX], font [FAMILY/SIZES],
line widths/dashes [VALUES], background and spacing [VALUES].

Protected scientific content: [STATEMENTS].
Protected exact text, numbers, and units: [TEXT LIST].
Protected layout orientation: [ORIENTATION].
Protected node count and identities: [COUNT + IDS/OBJECTS/LABELS].
Protected edges: [SOURCE -> TARGET, KIND, DIRECTED for every edge].
Required object/asset occurrence counts: [COUNTS].

Keep all protected content unchanged. Do not add, remove, merge, split, reverse,
or relabel scientific objects. Do not introduce data, mechanisms, captions,
legends, or decorative icons not supplied by the case. Keep labels legible and
inside the canvas. Produce a clean draft for editable vector reconstruction.
```

## Recording and review

- Append one record per actual invocation immediately after it returns; include failures and give retries separate records. Every changed figure needs a completed record.
- Set `model_call: true` only for an actual image-model request, and `synthetic: false` only for a real run. If no request was made, record `model_call: false`; never use these flags to make a manual fallback look generated.
- Save actual drafts under `/app/work/model/`, never as substitutes for final editable SVG.
- Inspect draft vs source before reconstruction. Model aesthetics never override the content map.
- The final PNG must be exported from the final SVG. Do not copy the model draft to the final PNG path.
- After the current SVG/PNG pair is ready, run `scripts/checkpoint.py` before the next model invocation. It reports `model_calls` by counting only records explicitly marked as real calls.
- `--allow-synthetic` is forbidden outside local fixture tests. Synthetic checkpoints always remain `partial`, even if structural QA passes.
- If no image tool is available or the call fails, report `partial`/`failed`; a manually drawn fallback is not a completed model run.
