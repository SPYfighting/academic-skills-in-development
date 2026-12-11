# redundant-defensive-editor v1.0.1

An evidence-bound Skill for removing redundant defensive expressions from a complete scientific discussion while preserving necessary limits and authorized scope.

## Requirements

- Python 3.10+ standard library only.
- A calling agent able to read the supplied case JSON and materials and write `/app/work/plan.json`.
- No network, API key, or personal credential.

## Use

1. Load `SKILL.md` through the host's Skill mechanism.
2. Inspect inputs:

   ```bash
   python3 scripts/editor_tool.py inspect --case /input/case.json --materials /input/materials
   ```

3. Follow `references/editing-workflow.md` to prepare the edit plan from the supplied evidence.
4. Validate and export:

   ```bash
   python3 scripts/editor_tool.py build \
     --case /input/case.json \
     --materials /input/materials \
     --plan /app/work/plan.json \
     --original-material <manuscript-path> \
     --output /app/output
   ```

5. Read `qa.json`, then use `render` to obtain the complete final body:

   ```bash
   python3 scripts/editor_tool.py render --result /app/output/result.json
   ```

## Outputs

- `revised.md`: complete revised discussion.
- `changes.md`: major changes and evidence.
- `result.json`: `case_id`, `result.text`, evidence, status, uncertainties, and input hashes.
- `qa.json`: deterministic validation and output hashes.

## Limits

The script validates and packages an agent-authored plan; it does not decide scientific meaning or rewrite prose. The calling agent must read the complete materials, preserve necessary qualifiers, and provide truthful status and evidence. Local constructed examples test software behavior only and are not official scores.
