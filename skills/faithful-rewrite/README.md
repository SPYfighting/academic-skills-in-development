# faithful-rewrite

A reusable Skill for faithful, drop-in rewriting of numbered scientific passages. Version 1.1.0 adds fixed Harbor paths, broader target-label recognition and per-target fidelity summaries.

## Quick start

```bash
python3 /skills/weekly-skill/scripts/extract_targets.py /input/case.json --work /app/work --out /app/output
# Draft /app/work/edits.json using the schema in SKILL.md.
python3 /skills/weekly-skill/scripts/build_result.py --work /app/work --out /app/output
```

Outputs:

- `/app/output/result.json` — unified machine-readable result
- `/app/output/result.md` — readable replacements and fidelity checklist
- `/app/work/targets.json` — extracted source targets, comments, highlights and context

## Requirements

Python 3.8+ standard library. No network access or third-party package is required. The source `.docx` is read but never modified.

## Failure behavior

The extractor writes a placeholder `result.json` even when the Word file is missing or unreadable. The builder reports missing/out-of-scope IDs, empty replacements, lost locked spans, citation/number differences and other lexical risks. Semantic fidelity remains the responsibility of the agent's source-to-revision checklist.
