---
name: evidence-bound-discussion
description: Draft a complete editable scientific discussion only from supplied research records and a source-labelled outline, separating established facts, unverified questions and future recommendations, binding every written claim to verbatim evidence, preserving necessary design boundaries and negative results, preventing unsupported defensive caveats and repeated disclaimers, and delivering discussion.md plus the case output contract in result.json.
---

# Evidence-bound scientific discussion

Produce the discussion body itself—not an outline, critique, source table or self-assessment. The author should be able to edit and paste the delivered text directly. Use the requested language, style, scope and length. Do not use the web or general knowledge to add scientific facts.

The deterministic helper discovers files, assigns source handles, checks the registry and assembles delivery files. **It does not draft, rewrite or scientifically validate prose. The model must perform source triage, claim calibration, scientific writing and semantic review.**

## Non-negotiable rules

1. Use only the supplied case, research records, outline, task instructions and output requirements. Examples in this Skill illustrate syntax, never reusable scientific content.
2. Keep three source layers distinct:
   - `fact`: reported observations, analyses, design features, boundaries and negative results;
   - `unverified_question`: a possibility, concern or proposed check that is not an established defect;
   - `future_recommendation`: an authorized next step, not a completed experiment or current finding.
3. Bind every claim that enters the body to a source ID and a short verbatim source quote. Do not invent evidence, references, mechanisms, significance, statistical results or research states.
4. A source-labelled possibility must not become “this study suffers from…”, “a limitation is…” or an established confound. Normally keep it out of the body and record it under `triage`/`omitted`; include it only if the case explicitly requests an unresolved question, and preserve its question status.
5. Preserve necessary scientific precision: sample and setting, comparator, direction, conditions, design limits, null findings, exceptions, evidence ownership, causal versus associative language, and supplied citations. Never delete these merely to sound confident.
6. Prevent defensive overhead at drafting time: no generic apology, stacked hedge, imaginary-reviewer rebuttal, vague limitation, repeated disclaimer or “not X but Y” reflex. State the supported finding and its positive scope instead. A lexical match is a prompt for review, not permission to delete a necessary qualifier.
7. Follow the case-specific outline and authorized scope. Do not add an unrelated literature review, methods section, generic limitations paragraph or boilerplate future work. Omit outline items only for a stated source-status or duplication reason, not because they are unfavorable.
8. Deliver only the complete discussion in `discussion.md` and the structured fields required by the actual contract. Source checks, triage, warnings and run records stay in work products or `result.json`, not as appendices to the prose.

## Runtime files

- `scripts/discussion_tool.py`: Python 3.8+ standard-library helper with `discover`, `register`, `check` and `package-check` commands.
- `config.json`: version, claim kinds, source layers and deterministic defensive-writing risk patterns.
- `references/evidence-protocol.md`: source triage, claim calibration and paragraph design.
- `references/defensive-review.md`: semantic review of unsupported defence versus necessary qualification.
- `references/contract.md`: registry schema, word counting, status and failure behavior.
- `examples/minimal_case/`: a tiny synthetic input and invocation notes, without a prewritten discussion answer.

## Workflow

### 0. Discover the real case and contract

Run the installed helper first:

```bash
python3 /skills/weekly-skill/scripts/discussion_tool.py discover /input/case.json --input-root /input --work /app/work --out /app/output
```

If the fixed Skill path is unavailable, replace `/skills/weekly-skill` with `/app/submission`. If `/input/case.json` is absent, omit the positional case path and let the helper discover one `case.json` or `input.json` under `--input-root`; when several exist, pass the intended path explicitly.

Read all of `/app/work/context.json`, especially:

- the raw `case` and its case-specific instructions;
- `task_files`, including common task and output requirements;
- the actual `output_contract` and `output_contract_path`; when the contract is supplied only as common prose, follow the full text in `task_files` and use `output_contract_documentation` to locate it;
- `evidence_catalog`, whose IDs are stable handles rather than a semantic judgement;
- `word_limits`, unresolved `discovery_warnings` and informational `discovery_notes`. A discovered common `output-requirements.md` is a real contract source, not an uncertainty; absence of both an inline/file contract and that common document remains a warning.

The helper writes an honest placeholder `/app/output/result.json`. Keep it updated through the later commands; do not reconstruct missing source material from a summary. If the case is unreadable or essential records are missing, report `unable_to_determine`/`failed`, identify the missing material and stop semantic drafting.

### 1. Triage before drafting

Read the actual source status on each outline item and research record. Do not infer status from where an item appears or from cautious wording alone. Build a source ledger covering all material relevant to the requested discussion:

| Source layer | Safe drafting action | Unsafe drift |
|---|---|---|
| `fact` | State the observation or analysis with its exact scope and evidence strength. | Turning association into causation, a design target into a measurement, or a null result into a positive effect. |
| `unverified_question` | Resolve from a supplied record if possible; otherwise omit from the prose unless requested and record the unresolved status. | Naming a confound, flaw, bias or failure as though already demonstrated. |
| `future_recommendation` | If authorized, write a specific next step tied to an existing finding or open question. | Claiming the work was done, adding generic “further research” padding, or converting a suggestion into a present limitation. |

A research record can support an interpretation without proving the interpretation. Use verbs that preserve that difference. A negative result and a real design boundary are `fact`, not defensive writing.

### 2. Plan paragraphs around claims

Use the outline's order unless the case permits restructuring. Each paragraph should have one identifiable job, for example:

1. principal finding and its evidence;
2. comparison, pattern or negative result with its comparator;
3. source-supported interpretation and alternative explanations actually present in the records;
4. necessary design scope or limitation, stated once where it affects interpretation;
5. specific future recommendation when the outline authorizes it.

Lead with the substantive point. Put the condition next to the claim it bounds. Do not begin with a caveat and do not end every paragraph by repeating the same limitation. Merge duplicate points without losing distinct evidence. If an accurate outline sentence is already direct, retain its substance rather than adding ornamental variation.

### 3. Draft and register the complete body

Write `/app/work/discussion.md` as plain editable prose. Separate paragraphs with one blank line. Do not add paragraph IDs, evidence tables, checklists, word counts or QA notes to this file. For a long discussion, save completed batches early, then assemble the full body before registration.

Create `/app/work/registry.json`. Align each `paragraphs` row to the corresponding blank-line-separated paragraph by order. Each `statement` must be a contiguous verbatim span of that paragraph; each `quote` must be a verbatim span of the named catalog source.

```json
{
  "triage": [
    {"source_id": "R1", "layer": "fact", "handling": "included", "reason": "Reported result."},
    {"source_id": "Q1", "layer": "unverified_question", "handling": "omitted", "reason": "No supplied record verifies this possibility."},
    {"source_id": "F1", "layer": "future_recommendation", "handling": "included", "reason": "Outline explicitly requests this next step."}
  ],
  "paragraphs": [
    {
      "id": "P01",
      "claims": [
        {
          "id": "P01-C01",
          "kind": "fact",
          "statement": "The exact claim sentence or clause as written in discussion.md",
          "evidence": [
            {"source_id": "R1", "quote": "A short exact span from the source record"}
          ],
          "note": "Why the evidence supports this strength and scope."
        }
      ]
    }
  ],
  "omitted": [
    {"source_id": "Q1", "reason": "Unverified question, not a demonstrated study defect."}
  ],
  "uncertainties": [],
  "review_notes": [],
  "result_extra": {}
}
```

Allowed claim kinds are `fact`, `interpretation`, `boundary`, `negative_result` and `future_recommendation`. Every kind needs at least one evidence binding. A recommendation can bind to the finding or outline item that motivates it. If a paragraph contains multiple propositions, register them separately rather than attaching a paragraph-wide list of weakly related sources.

Register the prose:

```bash
python3 /skills/weekly-skill/scripts/discussion_tool.py register --registry /app/work/registry.json --work /app/work
```

Fix all registration errors. Do not weaken a claim merely to make a quote match, and never fabricate a quote or source ID. If no source supports a desired sentence, remove the sentence or record why the task cannot be completed safely.

### 4. Perform two semantic reviews before mechanical checks

**Evidence pass:** Read each source quote, then the registered statement. Check evidence ownership, research state, comparator, direction, numbers and units, negation, exception, population/setting, causality and modality. Check that every necessary outline point is represented and every omitted item has a valid reason. Confirm that unresolved questions have not silently become defects.

**Defensive-expression pass:** Every flagged item now carries a sentence, a `decision` and the `evidence_anchors` found in that sentence. Work item by item:

- `revise` — the qualifier is redundant or unsupported. Rewrite that sentence to state the supported finding and its positive scope; keep every sourced fact it surrounds.
- `keep` — the qualifier carries sourced scope, a design detail or an authorized specific next step. Leave it in place and make sure the same claim still depends on it.
- `review` — judge by function: what scientific information does the phrase carry, which supplied source supports it, and would deletion change correctness, scope or reader use?

A `keep` finding is protected: never delete or weaken it to reduce warning count, and never answer it by moving the same caveat elsewhere. If a `revise` sentence also contains a necessary number, unit, comparator, direction or population, keep those tokens verbatim while removing only the redundant modality. Do not mechanically remove “may”, “however”, “not”, “only” or their Chinese equivalents; their function matters.

After any edit, update `registry.json` and rerun `register`. The helper cannot perform these semantic judgements.

### 5. Check and deliver

```bash
python3 /skills/weekly-skill/scripts/discussion_tool.py check --work /app/work --out /app/output
```

Inspect every warning as well as every error. Warnings are lexical review aids and do not invalidate necessary scientific language; unresolved factual uncertainty belongs in `uncertainties`, not in a defensive sentence. If the real contract requires an additional result field, preserve the unified outer fields and supply the additional field through `result_extra`. If it requires an additional artifact, create that artifact honestly before running `check`; never claim an artifact that does not exist. `result.artifacts` lists every contract-required artifact actually present at the final check, including additional files; a missing required file remains an error and is not listed as delivered.

The command writes:

- `/app/output/discussion.md`: the complete editable discussion only;
- `/app/output/result.json`: `case_id`, `result`, `evidence`, `status`, `uncertainties`, plus a deterministic run record and QA results.

`result` contains the full body, paragraph and claim mappings, triage, omissions, word-count details, the discovered contract, any common contract-document paths and the actual contract-required artifact manifest. `status=success` means structural checks passed with no unresolved uncertainties, **not** that the helper proved scientific correctness; lexical findings remain review warnings. The model remains responsible for the final semantic review.

## Failure handling and budget

- Reference budget: 64 model requests, 900 seconds, 16384 tokens per response including reasoning. Save the draft and registry incrementally when the case is long.
- Missing case or unreadable JSON: retain the placeholder result and explain the exact problem; do not invent a discussion.
- No inline `output_contract` but a discovered common `output-requirements.md`: read and follow that document; this alone does not force `partial`.
- Neither a structured contract nor a common output-requirements document: keep the discovery warning and `partial`; inspect the supplied task before drafting, and do not silently discard the unresolved contract warning.
- Missing research record for an outline claim: omit the unsupported assertion or mark the run partial; do not fill it with domain knowledge.
- Contradictory records: do not choose silently. Narrow the statement to what is supported or record the contradiction in `uncertainties`.
- Word-limit failure: revise the prose while preserving all key findings and boundaries, then register and check again. Do not truncate mid-paragraph.
- Extra defensive-pattern warning: review its function; explain intentional necessary wording in `review_notes` if useful. Never suppress a warning by deleting a key boundary.
- Interrupted run: keep any completed draft and ledger, but deliver `partial` rather than presenting an incomplete discussion as complete.

## Reuse

The helper accepts arbitrary nested case objects and common inline `output_contract` shapes. Paths are relocatable with `--input-root`, `--work` and `--out`. The workflow supports Chinese and English text, any number of paragraphs and any research domain. Source status and case instructions always override defaults. No network, model-specific SDK, external package or personal credential is required.
