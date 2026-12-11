# Edit-plan schema and decision rules

## Edit plan

Write one UTF-8 JSON object at `/app/work/plan.json`:

```json
{
  "original_text": "complete original discussion",
  "revised_text": "complete revised discussion",
  "changes": [
    {
      "id": "CH-001",
      "original_span": "exact original substring",
      "revised_span": "exact replacement substring or empty string",
      "reason": "why this is redundant and what evidence supports the edit",
      "evidence": ["research-record.md#L1-L4"]
    }
  ],
  "protected_items": [
    {
      "text": "exact text that must survive",
      "source": "research-record.md#L2"
    }
  ],
  "status": "success",
  "uncertainties": []
}
```

Rules enforced by `editor_tool.py build`:

- `original_text` is the complete original discussion, not an excerpt.
- Every change has a unique ID, a non-empty exact original span, a reason, and at least one supplied-material locator.
- Original spans must be unambiguous and non-overlapping.
- Applying all replacements to `original_text` must reproduce `revised_text` exactly. This accounts for every difference and prevents unauthorized rewriting.
- Every protected item must cite a supplied material or `case.json`. The cited source range must contain the protected text verbatim or after meaning-preserving normalization; weak term overlap is not accepted and downgrades the result to `partial` with `valid=false`.
- Normalization preserves inequality direction, signs, unit prefixes, `±`, `%`, `°`, `×`, division, arrows, and full-width variants mapped to one canonical form. Only case, whitespace, non-scientific punctuation, and sentence-final marks collapse.
- If a protected item survives only in a normalized equivalent form, the complete revision is exported with `partial` and a specific warning. A genuine deletion remains a hard failure.
- New or changed numbers, units, and comparators in a revised span must be locatable in the cited source range; otherwise the result is `partial` with a concrete uncertainty and `scientific_token_checks`.
- Evidence sources are relative supplied-material paths, optionally followed by `#` and a locator. Absolute paths and unsupplied sources are rejected.
- `status` is `success`, `partial`, or `failed`. `partial` and `failed` require specific uncertainties.
- A zero-change plan sets `revised_text` equal to `original_text` and uses an empty `changes` list.

## Semantic decision guide

Use `revise` only when the candidate adds no supported scientific function. Typical targets are an unsupported universal claim immediately denied, a doubt about a factor the materials do not report as a defect, or repeated generic caution that adds no new boundary.

Use `keep` when the expression carries a definition, comparison, method order, evidence limit, conclusion boundary, negative result, author recommendation, or locked scope. A necessary qualifier remains even if it sounds cautious.

Use `review` when the supplied materials cannot resolve the candidate. Do not invent a fact to make the decision easier. Preserve the original span and record the uncertainty outside the revised prose unless the editorial instructions authorize a neutral clarification.

## Output files

- `/app/output/revised.md`: complete revised discussion.
- `/app/output/changes.md`: major changes, reasons, evidence, and protected items.
- `/app/output/result.json`: outer fields `case_id`, `result`, `evidence`, `status`, `uncertainties`, plus input hashes and version metadata.
- `/app/output/qa.json`: deterministic checks and output hashes.

The final response repeats the complete `result.text`. The change log is supporting evidence, not a replacement for the full discussion.
