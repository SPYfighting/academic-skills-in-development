# Candidate judgment schema

## Input candidates

The tool accepts a candidate list from `case.json` under `candidates`, from an explicit `--candidates` file, or from `materials/candidates.json`. Each candidate needs a unique `id` and an exact `original_span` (or `span`, `text`, or `anchor`). Optional `trigger` metadata is retained for inspection but never determines the verdict.

## Judgments file

Write one UTF-8 JSON object at `/app/work/judgments.json`:

```json
{
  "judgments": [
    {
      "candidate_id": "CAND-001",
      "original_span": "exact candidate text",
      "observed_feature": "what is observable in the expression",
      "verdict": "应保留",
      "contextual_function": "the academic function in this context",
      "evidence": ["manuscript.md#paragraph-3", "research-record.md#L2-L4"],
      "handling_direction": "what to protect, or what empty object to clean without rewriting"
    }
  ],
  "status": "success",
  "uncertainties": []
}
```

Rules enforced by `context_judge.py build`:

- Every supplied candidate appears exactly once and input order is preserved.
- Candidate IDs outside the supplied list, duplicate judgments, and missing candidates are rejected.
- `original_span` must match the normalized candidate anchor and occur in the original material.
- `verdict` is exactly `应修改` or `应保留`; no third value is accepted.
- `observed_feature`, `contextual_function`, and `handling_direction` are non-empty.
- Every evidence locator names a supplied material or `case.json`.
- Rewrite fields such as `revised_text`, `replacement`, or `rewrite` are rejected.
- A candidate inside a supplied `locked_spans` entry cannot be marked `应修改`.
- `status` is `success`, `partial`, `unable_to_determine`, or `failed`; non-success states require uncertainties.

## Decision guide

A pattern is actionable only when it performs no needed function in the supplied context. Preserve expressions that define terms, order methods, state conditions, negate overreach, calibrate evidence, bound conclusions, or satisfy ethical constraints. When context is insufficient, keep the required binary verdict but state the unresolved issue in `uncertainties` and avoid inventing facts.

## Outputs

- `judgments.md`: readable per-candidate record.
- `result.json`: `case_id`, `result` list, `evidence`, `status`, `uncertainties`, and input hashes.
- `qa.json`: deterministic scope, anchor, field, binary, lock, and hash checks.

No output file contains a rewritten manuscript. If validation fails, the failure export retains only existing allowed fields from each raw judgment row, preserves row order, and uses `status: failed`; missing verdicts remain missing and all unexecuted QA checks are null.
