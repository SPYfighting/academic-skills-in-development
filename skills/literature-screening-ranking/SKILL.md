---
name: evidence-bound-literature-screening
description: Screen and rank a finite candidate literature snapshot against explicit research criteria. Use when a case provides a research question, candidate records, eligibility criteria, and an output contract; produces validated labels, exact evidence snippets, duplicate/version groups, deterministic ranking, QA, and honest partial results. Does not search live databases or claim global recall.
---

# Evidence-bound literature screening

## Purpose

Turn a finite candidate snapshot into a reviewable screening table without losing records or inventing evidence. The Harness agent performs semantic assessment; `screen.py` validates evidence, conserves inputs, groups duplicates, ranks deterministically, and exports audit files.

Use this Skill for candidate screening and prioritization. Do not use it to claim live database coverage, global recall, full-text review, systematic-review eligibility decisions, or human review.

## Inputs

1. Read `/input/case.json`, `/input/task.md`, and `environment/resources.yaml` when present.
2. Discover the real candidate array, research question, criteria, label schema, `k`, and `output_contract`. Preserve original fields and record identifiers.
3. If criteria are only prose, extract them into a working case file under `/app/work` with stable ids, `type: hard|soft`, and verbatim source text. Never invent missing criteria.
4. If the case already contains structured criteria, use them unchanged.

Supported candidate aliases include `candidates`, `records`, `papers`, `documents`, `results`, and `items`. Supported record id aliases include `id`, `record_id`, `paper_id`, and `doc_id`.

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

- Assess every candidate. Do not drop records.
- Use the case label schema. If absent, use `include_direct`, `include_indirect`, `uncertain`, `exclude`.
- `met` and `not_met` require an exact evidence substring from the named input field. Paraphrased evidence is rejected.
- A hard criterion `not_met` conflicts with inclusion and is downgraded to `uncertain`.
- Exclusion requires at least one hard criterion `not_met`; otherwise it is downgraded to `uncertain`.
- Missing assessments, invalid labels, unknown criteria, and invalid evidence remain visible in QA and produce a partial result.
- Use small batches or one record per model request. Stay within 64 model requests and 900 seconds; save partial assessments early.

## Run

Resolve the installed Skill explicitly; do not rely on the process working directory:

```bash
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/screen.py" ]; then
  SKILL_DIR=/app/submission
fi
python3 "$SKILL_DIR/screen.py" \
  --case /input/case.json \
  --assessments /app/work/assessments.json \
  --task /input/task.md \
  --output /app/output/result.json
```

`screen.py` uses only the Python standard library, performs no network requests, and writes:

- `/app/output/result.json`
- `/app/output/qa.json`
- `/app/output/screening.csv`

The result preserves every input record, duplicate/version group membership, exact evidence, score components, tie groups, `k`, sources, uncertainty, change log, and all discoverable `output_contract` fields plus `case_id`.

A recoverable validation or input problem is recorded in `qa` and `uncertainty`; after the three best-available artifacts are written, the command exits 0 so the Agent can inspect and deliver them. This exit code does not change `status: partial` or `status: failed` to success. An actual output-write failure remains a failed command.

## Local synthetic smoke

The following marked block is consumed by `bohrium/helpers/preflight_pkg.py --smoke`. It uses only the packaged synthetic example and writes into the temporary empty work directory:

```bash
# preflight-smoke
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/screen.py" ]; then
  SKILL_DIR=/app/submission
fi
python3 "$SKILL_DIR/screen.py" \
  --case /input/input.example.json \
  --assessments /input/assessments.example.json \
  --output /tmp/work_test/output/result.json
python3 -c 'import json; from pathlib import Path; p=Path("/tmp/work_test/output"); d=json.loads((p/"result.json").read_text(encoding="utf-8")); assert d["case_id"]=="synthetic-example-001"; assert d["status"]=="success"; assert d["input_count"]==d["output_record_count"]==3; assert [x["record_id"] for x in d["ranking"]]==["demo-1","demo-2","demo-3"]; assert d["qa"]["errors"]==[] and d["qa"]["warnings"]==[]; assert (p/"qa.json").is_file() and (p/"screening.csv").is_file()'
```

## Duplicate and ranking policy

- Exact normalized DOI matches form an automatic duplicate group. The most complete record is canonical; all members remain in `records`.
- Same normalized title plus first-author surname and compatible year is flagged as `possible_version` for review, not silently merged.
- Ranking is by label tier, hard-criterion coverage, evidence completeness, confidence, soft-criterion coverage, then stable title/DOI/record-id tie breakers.
- `top_k` is emitted only when the case supplies a valid `k`; otherwise the full ranking is returned.

## Self-check before finishing

1. Confirm `input_count == output_record_count`.
2. Confirm every `met`/`not_met` evidence quote is an exact input substring.
3. Confirm every duplicate member is traceable to its canonical record or review group.
4. Confirm `result.json` has `case_id` and every discoverable `output_contract` field.
5. Confirm empty input, missing metadata, conflicts, ties, and failures are represented honestly.
6. If QA is partial, report the limits; do not relabel partial as success.

## Boundaries

- No live database queries or coverage claims.
- No full-text reading, writing, or formal systematic-review decisions.
- No fabricated citations, retractions, publication status, or human review.
- Local synthetic self-tests demonstrate implementation behavior only, not official scores.
