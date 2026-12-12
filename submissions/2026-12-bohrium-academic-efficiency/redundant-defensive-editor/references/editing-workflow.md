# Editing workflow

1. Read the complete manuscript, research record, editorial requirements, case instructions, and output contract.
2. Mark protected spans: nonrandomized design, negative results, reported limitations, comparators, populations, conditions, author recommendations, locked text, numbers, units, and scientific symbols.
3. Find candidate unsupported doubts, universal-claim prebuttals, repeated vague retreats, and generic defensive padding.
4. For each candidate, decide `revise`, `keep`, or `review` from its function and supplied evidence. A surface pattern is not a decision.
5. Write the complete revised discussion to `/app/work/revised.md` using the smallest necessary sentence-level edits. Zero changes is valid.
6. Write `/app/work/changes.md` with each major change and the exact material anchor supporting it.
7. Run `scripts/finalize.py build` to export `revised.md`, `changes.md`, `result.json`, and `qa.json`.
8. Return the complete revised discussion in the final response.

Never delete a necessary qualifier merely to sound confident. Never turn an unreported factor into a stated defect. Never change scientific meaning to reduce warning count.
