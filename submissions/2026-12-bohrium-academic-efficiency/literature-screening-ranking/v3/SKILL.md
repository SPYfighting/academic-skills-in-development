---
name: evidence-bound-literature-screening
description: Screen and rank a finite candidate literature snapshot against explicit research criteria. Use when a case provides a research question, candidate records, eligibility criteria, and an output contract; produces criterion-level direct evidence with input locators, evidence-calibrated relevance scores, duplicate/version groups, deterministic ranking, QA, and honest partial results. Does not search live databases, infer missing full text, equate relevance with study quality, or claim global recall.
---

# Evidence-bound literature screening

## Purpose

Turn a finite candidate snapshot into a reviewable screening table without losing bibliographic facts or inventing evidence. The Harness agent performs criterion-by-criterion semantic assessment against the user's query; `screen.py` validates exact evidence, derives input locators, calibrates confidence by evidence coverage, conserves inputs, groups duplicates, ranks deterministically, and exports audit files.

Use this Skill for candidate screening and prioritization. Do not use it to claim live database coverage, global recall, full-text review, systematic-review eligibility decisions, or human review.

## Inputs

1. Read `/input/case.json`, `/input/task.md`, and `environment/resources.yaml` when present.
2. Discover the real candidate array, research question, criteria, label schema, `k`, and `output_contract`. Preserve original fields and record identifiers.
3. If criteria are only prose, extract them into a working case file under `/app/work` with stable ids, `type: hard|soft`, and verbatim source text. Never invent missing criteria.
4. If the case already contains structured criteria, use them unchanged.
5. For each candidate, first retain the supplied bibliographic facts and available text exactly. Then make an evidence matrix covering every inclusion/exclusion criterion; do not skip a condition because the title looks relevant.

Supported candidate aliases include `candidates`, `records`, `papers`, `documents`, `results`, and `items`. Supported record id aliases include `id`, `record_id`, `paper_id`, and `doc_id`. Missing abstract or full text is an evidence limitation, not a negative finding.

## Assessment contract

Write `/app/work/assessments.json` as a list with one entry per input record:

```json
{
  "record_id": "original-record-id",
  "label": "include_direct",
  "confidence": 0.92,
  "reason": "One sentence tied to the criteria.",
  "criteria": [
    {
      "criterion_id": "C1",
      "status": "met",
      "evidence": {"field": "abstract", "quote": "exact substring from the input"},
      "note": "optional"
    }
  ]
}
```

Rules:

- Assess every candidate and every criterion. Do not drop records or silently omit unanswered conditions.
- Use the case label schema. If absent, use `include_direct`, `include_indirect`, `uncertain`, `exclude`.
- `met` means the shortest sufficient verbatim span directly establishes that this record satisfies the specific query criterion. `not_met` requires a verbatim span that directly establishes a mismatch (for example, an explicitly different population); absence of a mention is never `not_met`.
- `uncertain` means not addressed, ambiguous, conflicting, or unavailable in the supplied record. An optional quote may provide context but does not count as decisive evidence. Do not infer missing methods, populations, outcomes, or full-text content.
- Every `met` and `not_met` requires an exact evidence substring from the named input field. Paraphrased evidence is rejected. The script derives `evidence.locator` with record id, field, Unicode code-point start/end, and all occurrence starts; do not trust model-invented offsets.
- `include_direct` is for a record that directly addresses the query target and meets every hard criterion. `include_indirect` is relevant but indirect or partly unresolved. These are relevance labels, not study-quality grades.
- A hard criterion `not_met` conflicts with inclusion and is downgraded to `uncertain`.
- Exclusion requires direct evidence for at least one hard criterion `not_met`; otherwise it is downgraded to `uncertain`. Lack of an abstract/full text alone cannot justify exclusion.
- Set self-reported confidence from what is actually visible. The script calibrates it by hard-criterion evidence coverage (or all-criterion coverage when no hard criteria exist), so uncertainty cannot be hidden by a high self-report.
- Do not use journal prestige, citation counts, publication venue, or perceived study quality as relevance evidence unless the user explicitly makes one a query criterion.
- Missing assessments, invalid labels, unknown criteria, and invalid evidence remain visible in QA and produce a partial result.
- Use small batches or one record per model request. Stay within 64 model requests and 900 seconds; save partial assessments early.

## Run

Use the installed Skill path explicitly:

```bash
python3 /skills/weekly-skill/screen.py \
  --case /input/case.json \
  --assessments /app/work/assessments.json \
  --task /input/task.md \
  --output /app/output/result.json
```

`screen.py` uses only the Python standard library, performs no network requests, and writes:

- `/app/output/result.json`
- `/app/output/qa.json`
- `/app/output/screening.csv`

The result preserves every input record and its original bibliographic payload, duplicate/version group membership, exact evidence and locators, score components, tie groups, `k`, sources, uncertainty, change log, and all discoverable `output_contract` fields plus `case_id`.

## Local synthetic smoke

The following marked block is consumed by `bohrium/helpers/preflight_pkg.py --smoke`. It uses only the packaged synthetic example and writes into the temporary empty work directory:

```bash
# preflight-smoke
python3 /skills/weekly-skill/screen.py \
  --case /input/input.example.json \
  --assessments /input/assessments.example.json \
  --output /tmp/work_test/output/result.json
python3 -c 'import json; from pathlib import Path; p=Path("/tmp/work_test/output"); d=json.loads((p/"result.json").read_text(encoding="utf-8")); assert d["case_id"]=="synthetic-example-001"; assert d["status"]=="success"; assert d["input_count"]==d["output_record_count"]==3; assert [x["record_id"] for x in d["ranking"]]==["demo-1","demo-2","demo-3"]; assert all(c["evidence"]["locator"] is not None for r in d["records"] for c in r["criteria"] if c["evidence"]["valid"]); assert d["qa"]["errors"]==[] and d["qa"]["warnings"]==[]; assert (p/"qa.json").is_file() and (p/"screening.csv").is_file()'
```

## Duplicate and ranking policy

- Exact normalized DOI matches form an automatic duplicate group. The most complete record is canonical; all members remain in `records`.
- Same normalized title plus first-author surname and compatible year is flagged as `possible_version` for review, not silently merged.
- Ranking is by label tier, decisive hard-criterion evidence coverage, decisive all-criterion evidence completeness, evidence-calibrated confidence, soft-criterion coverage, then stable normalized-title/DOI/record-id tie breakers. `met` and supported `not_met` both contribute to evidence coverage; `uncertain` does not.
- The relevance score uses the original v1 weighted components, with `confidence` now calibrated by evidence coverage. It does not measure study quality.
- Records with identical score components share a deterministic tie group; final order never depends on input order or randomness.
- `top_k` is emitted only when the case supplies a valid `k`; otherwise the full ranking is returned.

## Self-check before finishing

1. Confirm `input_count == output_record_count`.
2. Confirm every `met`/`not_met` evidence quote is an exact, criterion-responsive input substring and its locator points back to that field.
3. Confirm uncertain conditions were not counted as decisive coverage and confidence was reduced when hard evidence is incomplete.
4. Confirm every duplicate member is traceable to its canonical record or review group.
5. Confirm `result.json` has `case_id` and every discoverable `output_contract` field.
6. Confirm empty input, missing metadata/full text, conflicts, ties, and failures are represented honestly; absence of evidence is not exclusion.
7. If QA is partial, report the limits; do not relabel partial as success.

## Boundaries

- No live database queries or coverage claims.
- No full-text reading, writing, or formal systematic-review decisions.
- No fabricated citations, retractions, publication status, or human review.
- Local synthetic self-tests demonstrate implementation behavior only, not official scores.
