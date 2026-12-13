---
name: ai-feature-context-judge
description: Judge each script-flagged candidate in a scientific manuscript as 应修改 or 应保留 by reading its anchor and surrounding context, while preserving definitions, method order, conditions, negation, evidence limits, conclusion boundaries, and locked scope. Use when a candidate list, complete manuscript, editorial scope, and supporting research notes are supplied and the task is contextual review rather than rewriting or authorship detection.
---

# AI Feature Context Judge

Separate a formal pattern match from an editorial conclusion. Work only on the supplied candidate list and never rewrite the manuscript.

## Workflow

0. Resolve the installed Skill without relying on the current working directory:

   ```bash
   SKILL_DIR=/skills/weekly-skill
   if [ ! -f "$SKILL_DIR/scripts/context_judge.py" ]; then
     SKILL_DIR=/app/submission
   fi
   ```

1. Run `python3 "$SKILL_DIR/scripts/context_judge.py" inspect --case /input/case.json --materials /input/materials --original-material <manuscript-path>` to list files, hashes, extracted text, and normalized candidates. Discover the real schema rather than assuming field names.
2. Read the complete manuscript, candidate list, author scope, locked requirements, terminology, and research-design notes. Build a context packet for every candidate: exact span, sentence, paragraph, neighbors, section role, audience, author intent, and any concrete cross-section dependency.
3. Treat the script trigger as a candidate signal only. Record the observed expression feature separately from its contextual function. An AI-like stock phrase is not automatically an editing problem; identify a concrete contextual cost before revising it.
4. Read `references/action-calibration.md`. Assess academic register, audience, author intent, local versus global function, and fidelity constraints. Protect research objects, facts, terminology, method order, applicable conditions, negation, uncertainty, causal strength, evidence and conclusion boundaries, and authorial tone.
5. Decide exactly one verdict per candidate: `应修改` or `应保留`. Then begin `handling_direction` with exactly one calibrated action: `保留：`, `微调：`, `重写：`, or `需证据：`. Use `保留` when the feature does useful work or no defect is established; `微调` for a demonstrated local style problem; `重写` only when the whole candidate is severely templated and local cleanup cannot restore its function; and `需证据` when factual support must be verified. Missing corroboration alone does not prove a defect. `重写` is a handling direction, never replacement prose.
6. Provide traceable evidence from the candidate sentence, adjacent paragraph, or designated anchor. Explain what must be protected. For every revision verdict, name only the object to treat and the facts, scientific qualifiers, and tone that must survive; do not provide replacement prose.
7. Write `/app/work/judgments.json` using `references/judgment-schema.md`. Cover every candidate exactly once, in input order. Put unresolved material conflicts in `uncertainties`; do not add a third verdict.
8. Run `python3 "$SKILL_DIR/scripts/context_judge.py" build --case /input/case.json --materials /input/materials --judgments /app/work/judgments.json --original-material <manuscript-path> --output /app/output`.
9. Read `/app/output/qa.json` and `/app/output/judgments.md`. Preserve the complete best available judgment list if a recoverable issue remains, and mark `status` truthfully. After a handled build error, the tool writes best-available `result.json`, `judgments.md`, and `qa.json` before returning 0; it does not invent missing verdicts or relabel failure as success. Actual output-write failures remain nonzero.
10. The final response reports the per-candidate judgments. `/app/output/result.json` must contain `case_id`, a `result` list, `evidence`, `status`, and `uncertainties`; it must not contain rewritten manuscript text.

## Local synthetic smoke

The marked block uses packaged synthetic text inputs, not P01/M02 or a formal case:

```bash
# preflight-smoke
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/context_judge.py" ]; then
  SKILL_DIR=/app/submission
fi
python3 "$SKILL_DIR/scripts/context_judge.py" build \
  --case /input/case.json --materials /input/materials \
  --judgments /input/judgments.json --original-material original.md \
  --output /tmp/work_test/output
python3 -c 'import json; from pathlib import Path; p=Path("/tmp/work_test/output"); d=json.loads((p/"result.json").read_text(encoding="utf-8")); q=json.loads((p/"qa.json").read_text(encoding="utf-8")); assert d["case_id"]=="LOCAL-SMOKE"; assert d["status"]=="success"; assert len(d["result"])==2; assert q["passed"] is True; assert (p/"judgments.md").is_file()'
```

## Boundaries

- Use only supplied materials; no network, personal credentials, or unsupplied resources.
- Do not infer whether the author used AI, run an authorship detector, or treat a detector score as an editorial verdict.
- Do not add candidates, comment on unlisted sentences as processing targets, or output replacement text.
- Do not mark a candidate inside a supplied locked span as `应修改`.
- Do not claim official scores, hidden-case results, P01/M02 completion, or checks that were not run.
