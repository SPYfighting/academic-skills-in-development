# ai-feature-context-judge v1.2.0

A context-bound Skill for deciding whether each script-flagged expression in a scientific manuscript is an editing problem or a normal academic expression that must be kept.

## Requirements

- Python 3.10+ standard library only.
- A calling agent that can read the supplied case JSON, Word/text materials, and candidate list and write `/app/work/judgments.json`.
- No network, API key, or personal credential.

## Use

1. Load `SKILL.md` through the host's Skill mechanism. Resolve the installation explicitly:

   ```bash
   SKILL_DIR=/skills/weekly-skill
   if [ ! -f "$SKILL_DIR/scripts/context_judge.py" ]; then
     SKILL_DIR=/app/submission
   fi
   ```

2. Inspect inputs:

   ```bash
   python3 "$SKILL_DIR/scripts/context_judge.py" inspect \
     --case /input/case.json \
     --materials /input/materials \
     --original-material <manuscript-path>
   ```

3. Follow `references/judgment-schema.md` and `references/action-calibration.md` to write context-grounded judgments. Keep the strict binary verdict, and prefix each handling direction with one of `保留：`, `微调：`, `重写：`, or `需证据：`. Treat these as calibrated actions, not additional verdicts or rewritten prose.
4. Validate and export:

   ```bash
   python3 "$SKILL_DIR/scripts/context_judge.py" build \
     --case /input/case.json \
     --materials /input/materials \
     --judgments /app/work/judgments.json \
     --original-material <manuscript-path> \
     --output /app/output
   ```

5. Read `qa.json`, then render the judgment list:

   ```bash
   python3 "$SKILL_DIR/scripts/context_judge.py" render --result /app/output/result.json
   ```

## Outputs

- `judgments.md`: per-candidate observations, functions, evidence, and handling directions prefixed by `保留：`, `微调：`, `重写：`, or `需证据：`.
- `result.json`: `case_id`, `result` list, `evidence`, `status`, `uncertainties`, and input hashes.
- `qa.json`: deterministic validation and output hashes.

After a handled build-processing error, the tool still writes all three outputs with `status: failed`, preserves existing allowed judgment fields without inventing verdicts, and returns 0 only after the writes succeed. Output I/O failures remain nonzero. The `examples/` inputs are synthetic local smoke fixtures, not P01/M02 records or prepared formal answers.

## Limits

The script validates and packages agent-authored judgments; it does not decide scientific meaning, detect authorship, or rewrite prose. The calling agent must read the complete context and provide truthful evidence and status. The four action labels calibrate the existing handling-direction string without changing the result schema. `重写` is only a candidate-scoped recommendation level, never replacement text; `需证据` does not automatically imply a defect. Local constructed examples test software behavior only and are not official scores or P01/M02 records.
