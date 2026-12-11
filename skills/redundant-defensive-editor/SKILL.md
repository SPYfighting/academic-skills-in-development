---
name: redundant-defensive-editor
description: Revise a complete scientific discussion by removing unsupported doubts, prebuttals, and repeated vague retreats while preserving reported limitations, negative results, design boundaries, author recommendations, locked text, and the authorized editing scope. Use when a manuscript, research record, and editorial instructions are supplied and the task is evidence-bound minimal editing rather than free rewriting.
---

# Redundant Defensive Expression Editor

Use the supplied research record and editorial requirements as the only scientific evidence. Produce a complete revised discussion, a concise change log with material anchors, and an honest machine-readable result. Do not infer authorship or run an AI detector.

## Workflow

1. Run `scripts/editor_tool.py inspect --case /input/case.json --materials /input/materials` to list files, hashes, and extractable text. Discover the real schema; do not assume field names that are absent.
2. Read the complete original manuscript, research record, and editorial requirements. Record the authorized scope, locked spans, design boundaries, comparisons, negative results, reported limitations, and author recommendations.
3. Locate candidate unsupported doubts, universal-claim prebuttals, and repeated vague retreats. A surface pattern is only a candidate; decide from context and supplied evidence.
4. Classify each candidate as `revise`, `keep`, or `review`. `keep` protects necessary qualifiers; `review` marks insufficient material and must not become an invented limitation.
5. Make the smallest necessary sentence-level edits. Preserve paragraph order, terminology, numbers, units, comparators, comparison objects, and all text outside the authorized scope. Zero changes is valid when the original is already appropriate. Never normalize away a scientific symbol to make a source match.
6. Write `/app/work/plan.json` using the schema in `references/editing-workflow.md`. The plan must account for every difference between `original_text` and `revised_text`; the tool rejects unaccounted or overlapping changes.
7. Run `scripts/editor_tool.py build --case /input/case.json --materials /input/materials --plan /app/work/plan.json --original-material <discovered-manuscript-path> --output /app/output`. If the original material path cannot be identified safely, omit `--original-material` and record that uncertainty.
8. Read `/app/output/qa.json`, `/app/output/revised.md`, and `/app/output/changes.md`. If a recoverable issue remains, preserve the complete best available text and mark `status: partial` with a specific uncertainty. Do not turn warnings into silent success.
9. The final response must contain the complete discussion body from `/app/output/revised.md`, not only a diff or summary. Ensure `/app/output/result.json` has `case_id`, `result.text`, `evidence`, `status`, and `uncertainties`, and that `result.text` equals the final body.

## Boundaries

- Work only from the supplied materials; no network, personal credentials, or unsupplied resources.
- Do not rewrite the whole discussion, add candidate explanations, or change scientific meaning.
- Do not delete nonrandomized-design boundaries, negative results, reported limitations, author recommendations, or locked text merely because they sound cautious.
- Do not turn an unreported factor into a stated study defect. Keep it unresolved or use the precise limitation actually reported.
- Do not claim official scores, hidden-case results, or checks that were not run.
