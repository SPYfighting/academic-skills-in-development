# Evidence-bound literature screening v2

A deterministic, auditable Skill for screening a finite candidate literature snapshot against explicit research criteria.

## What it does

- validates one semantic assessment per input record;
- requires exact evidence snippets for criterion decisions;
- preserves every input record and duplicate/version member;
- ranks canonical records with explicit score components and tie rules;
- reports missing metadata, conflicts, invalid evidence, and partial status;
- exports `result.json`, `qa.json`, and `screening.csv`.

## What it does not do

It does not query live databases, claim global recall, read full text, perform formal systematic-review screening, or fabricate human review, retractions, citations, or publication status.

## Requirements

Python 3.10+; standard library only. No installation, API key, network access, or personal files are required.

## Quick start

Prepare a case JSON and an assessments JSON following [SKILL.md](SKILL.md), then run:

```bash
python3 screen.py --case case.json --assessments assessments.json --output result.json
```

The case must contain a candidate list and should contain `case_id`, `research_question`, `criteria`, optional `label_schema`, optional `k`, and the real `output_contract` when supplied.

See [examples/input.example.json](examples/input.example.json) and [examples/assessments.example.json](examples/assessments.example.json). The example is synthetic and explicitly marked; it is not an official case or answer.

## Output

- `result.json`: full records, evidence, duplicate groups, ranking, top-k, sources, uncertainty, change log, QA, and contract fields.
- `qa.json`: counts, errors, warnings, and missing contract fields.
- `screening.csv`: flat review table.

## Method and limits

The Harness agent performs semantic assessment. `screen.py` validates and deterministically post-processes that assessment. If evidence is not an exact substring, a label conflicts with hard criteria, or assessments are missing, the affected record becomes uncertain and the run is partial.

Exact DOI duplicates are grouped automatically. Possible preprint/published versions are flagged for review rather than silently merged. Ranking never uses citation counts or journal impact unless the case explicitly supplies such a criterion.

## Validation

The accompanying local self-test uses synthetic positive, boundary, and failure fixtures. It checks conservation, evidence validation, duplicate grouping, deterministic ranking, output-contract preservation, CSV export, empty input, malformed assessments, and package safety. It is not an official score.

## Version

1.1.0 — v2 non-blocking delivery. See [CHANGELOG.md](CHANGELOG.md).
