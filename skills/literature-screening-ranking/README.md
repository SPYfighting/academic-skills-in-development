# Evidence-bound literature screening v1.2

A deterministic, auditable Skill for screening a finite candidate literature snapshot against explicit research criteria.

## What it does

- validates one query-targeted semantic assessment per input record and every criterion;
- requires direct, exact evidence snippets for criterion decisions and derives input-owned locators;
- preserves every input record, its original bibliographic facts, and duplicate/version members;
- ranks canonical records with evidence-calibrated confidence, explicit score components, and deterministic tie rules;
- reports missing metadata, conflicts, invalid evidence, and partial status;
- exports `result.json`, `qa.json`, and `screening.csv`.

## What it does not do

It does not query live databases, claim global recall, infer unavailable abstract/full-text content, perform formal systematic-review screening, equate relevance with study quality, or fabricate human review, retractions, citations, or publication status.

## Requirements

Python 3.10+; standard library only. No installation, API key, network access, or personal files are required.

## Quick start

Prepare a case JSON and an assessments JSON following [SKILL.md](SKILL.md), then run:

```bash
python3 /skills/weekly-skill/screen.py --case /input/case.json --assessments /app/work/assessments.json --output /app/output/result.json
```

The case must contain a candidate list and should contain `case_id`, `research_question`, `criteria`, optional `label_schema`, optional `k`, and the real `output_contract` when supplied.

See [examples/input.example.json](examples/input.example.json) and [examples/assessments.example.json](examples/assessments.example.json). The example is synthetic and explicitly marked; it is not an official case or answer.

## Output

- `result.json`: full records and original bibliographic payloads, criterion evidence with locators, duplicate groups, evidence-calibrated ranking, top-k, sources, uncertainty, change log, QA, and contract fields.
- `qa.json`: counts, errors, warnings, and missing contract fields.
- `screening.csv`: flat review table.

## Method and limits

The Harness agent performs semantic assessment against each user criterion. `met` and `not_met` require a direct verbatim span; `uncertain` is used for missing or ambiguous information and does not gain coverage merely by having a quote. `screen.py` verifies exact substrings, computes `evidence.locator` (record id, field, Unicode code-point start/end and all occurrence starts), and deterministically post-processes the assessment. Model-supplied offsets are not trusted.

`hard_coverage` is the fraction of hard criteria with supported `met` or `not_met` decisions. `evidence_completeness` is the equivalent fraction across all criteria. Output `confidence` is the model's self-report multiplied by hard coverage (or all-criterion coverage when there are no hard criteria). The v1 score formula and deterministic title/DOI/record-id tie breakers are unchanged; only the coverage and confidence inputs are calibrated. Relevance is not a study-quality score.

If evidence is not an exact substring, a label conflicts with hard criteria, or assessments are missing, the affected record becomes uncertain and the run is partial. An exclusion always needs direct evidence of at least one hard-criterion mismatch; absent full text or an unmentioned criterion is not a mismatch.

Exact DOI duplicates are grouped automatically. Possible preprint/published versions are flagged for review rather than silently merged. Ranking never uses citation counts or journal impact unless the case explicitly supplies such a criterion.

## Validation

The accompanying focused local self-test uses synthetic complete-record, missing-full-text, boundary inclusion/exclusion, calibration, and tie fixtures, plus conservation and package checks. It verifies implementation behavior only; it is not an official score or evidence of benchmark improvement.

## Version

1.2.0 — v3 evidence-coverage and calibration branch from the 67-point v1 champion. See [CHANGELOG.md](CHANGELOG.md).
