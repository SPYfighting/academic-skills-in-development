# Runtime and output contract

## Discovery

`discover [CASE]` accepts a JSON object, finds a nested `output_contract`, reads common task/output files when present, and writes:

- `work/context.json`: raw case, contract, source catalog, task texts and discovered word limits;
- `output/result.json`: an early `unable_to_determine` placeholder.

When there is no inline/JSON `output_contract`, `output_contract_documentation` lists any discovered common `output-requirements.md`. The model must read that full document in `task_files`. Its presence is recorded in `discovery_notes`, not `discovery_warnings`, so a complete conforming run is not mislabelled `partial` merely because the contract is prose in `common/`. If neither form is present, the discovery warning remains an unresolved uncertainty.

Source IDs come from explicit `evidence_id`, `record_id`, `outline_id`, `question_id`, `item_id`, `finding_id`, `source_id` or `id` fields. Text-bearing objects without IDs receive deterministic `SRC###` handles. Always inspect the raw record and its JSON path; an automatically assigned handle is not evidence of source status.

## Discussion and registry

`discussion.md` is model/author-written plain text. Paragraphs are separated by blank lines. `registry.json` has this shape:

```json
{
  "triage": [
    {"source_id": "R1", "layer": "fact", "handling": "included", "reason": "..."}
  ],
  "paragraphs": [
    {
      "id": "P01",
      "claims": [
        {
          "id": "P01-C01",
          "kind": "fact",
          "statement": "verbatim statement span in paragraph one",
          "evidence": [{"source_id": "R1", "quote": "verbatim source span"}],
          "note": "calibration note"
        }
      ]
    }
  ],
  "omitted": [{"source_id": "Q1", "reason": "unverified and not requested"}],
  "uncertainties": [],
  "review_notes": [],
  "result_extra": {}
}
```

Rules:

- registry paragraph rows must match discussion paragraphs in order and count;
- each paragraph needs at least one claim;
- claim kinds: `fact`, `interpretation`, `boundary`, `negative_result`, `future_recommendation`;
- each statement must occur verbatim in its paragraph;
- each claim needs at least one source binding;
- each quote must occur verbatim in the catalogued source after whitespace normalization;
- triage layers: `fact`, `unverified_question`, `future_recommendation`;
- `result_extra` can add case-required result fields but cannot replace the standard body and evidence fields built by the helper. Every field name explicitly listed in `output_contract.required_result_fields` must be present after standard fields and `result_extra` are assembled. A missing declared field produces a named error, exit code 2 and `status=failed`; this check verifies presence, not the scientific adequacy of the value.

Run `register --registry ... --work ...` after every prose or registry edit. It writes `work/evidence_ledger.json` and returns nonzero on registration errors.

## Word counting

The helper recognizes `min_words`, `word_min`, `min_word_count`, `minimum_words`, corresponding maximum keys, and `word_range`/`word_count_range` as a two-item array, object or explicit numeric range string. When several machine-readable limits occur, it uses the tightest compatible limits and reports their paths. It does not infer limits from arbitrary prose; the model must read task instructions too.

For predominantly Latin text, `word_count` counts alphanumeric tokens, retaining internal apostrophes/hyphens. For predominantly CJK text, it counts CJK characters plus Latin tokens. Both component counts and the selected method are included in `word_count_details`.

## Final artifacts and status

`check` always retains the unified outer fields:

- `case_id`;
- `result` (full discussion, paragraphs, claims, triage, word count, contract and common contract-document paths);
- `evidence` (paragraph/claim/source path/quote mappings);
- `status`;
- `uncertainties`.

It also writes `run_record` with input hashes, semantic-review disclaimer, errors and lexical warnings. `discussion.md` contains only the body. Additional files named by machine-readable `required_artifacts` or `required_files` are checked; create them separately when required. `result.artifacts` lists the complete contract-required set actually present at the final check, including additional files. A missing required artifact produces an error and is omitted from that delivered-artifact list rather than being falsely claimed.

- `success`: no structural errors and no declared/discovery uncertainties; semantic correctness still requires model review.
- `partial`: no structural errors but unresolved uncertainties remain.
- `failed`: empty/inconsistent draft, invalid evidence, count/range violation, missing required artifact or missing explicitly declared required result field.

Lexical warnings are recorded under `run_record.qa.warnings` and do not automatically change status. The process returns exit code 0 for `success`/`partial`, and 2 for discovery, registration or final-check errors.

## Package validation

`package-check --root PATH` checks required documents, YAML frontmatter delimiters and simple `name`/`description` fields, the three SUBMISSION headings, UTF-8 decoding, NUL bytes, symlinks, high-confidence credential shapes, 50-file/500-KiB-per-file/2-MiB-total limits. It does not replace review of scientific content or the actual platform dry run.
