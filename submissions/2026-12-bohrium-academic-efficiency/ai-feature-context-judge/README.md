# ai-feature-context-judge v1.0.0

A context-bound Skill for deciding whether each script-flagged expression in a scientific manuscript is an editing problem or a normal academic expression that must be kept.

## Requirements

- Python 3.10+ standard library only.
- A calling agent that can read the supplied case JSON, Word/text materials, and candidate list and write `/app/work/judgments.json`.
- No network, API key, or personal credential.

## Use

1. Load `SKILL.md` through the host's Skill mechanism.
2. Inspect inputs:

   ```bash
   python3 scripts/context_judge.py inspect \
     --case /input/case.json \
     --materials /input/materials \
     --original-material <manuscript-path>
   ```

3. Follow `references/judgment-schema.md` to write context-grounded judgments.
4. Validate and export:

   ```bash
   python3 scripts/context_judge.py build \
     --case /input/case.json \
     --materials /input/materials \
     --judgments /app/work/judgments.json \
     --original-material <manuscript-path> \
     --output /app/output
   ```

5. Read `qa.json`, then render the judgment list:

   ```bash
   python3 scripts/context_judge.py render --result /app/output/result.json
   ```

## Outputs

- `judgments.md`: per-candidate observations, functions, evidence, and handling directions.
- `result.json`: `case_id`, `result` list, `evidence`, `status`, `uncertainties`, and input hashes.
- `qa.json`: deterministic validation and output hashes.

## Limits

The script validates and packages agent-authored judgments; it does not decide scientific meaning, detect authorship, or rewrite prose. The calling agent must read the complete context and provide truthful evidence and status. Local constructed examples test software behavior only and are not official scores or P01/M02 records.
