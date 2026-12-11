---
name: faithful-rewrite
description: Rewrite only the numbered, editor-flagged passages of a scientific Word manuscript into drop-in text that removes AI-style padding, repetition and mechanical structure while preserving facts, research status, terminology, citation placement, evidence relations and claim strength. Use when /input/case.json points to a .docx with targets such as E01-E08 and the required output is per-passage replacements plus a fidelity checklist under case_id/result/evidence/status/uncertainties.
---

# Faithful rewrite of flagged scientific passages

The editor has already chosen the passages. Produce a replacement an author can paste into the manuscript, not a critique and not a list of synonym swaps. Rewrite the whole numbered paragraph when needed for cohesion, but do not touch unnumbered paragraphs.

## 执行契约

1. 先运行抽取脚本并读取 `/input/task.md`、共用任务、共用输出要求、案例特定指令和 `output_contract`。
2. 只改编号目标；未编号段落只读。
3. 先保真，再改善表达；不能补造事实、引文、数据或研究状态。
4. 8 个目标分两批草拟，每批 4 个；每批保存一次。
5. 每段保留最关键的 1–4 条保真记录，优先覆盖研究状态、证据归属、比较方向和结论边界。
6. 已解释的词法差异写入 `review_note`；真正需要作者确认的才写 `review_flag` 或 `pending_review=true`。
7. 用 `references/ai-patterns.md` 做第二遍模式清扫，并在 `pattern_code` 记录主要模式。

## Non-negotiable invariants

1. Edit only numbered targets (`E01`, `E02`, ...). Yellow highlighting locates the defect; the numbered paragraph is the replacement unit.
2. Preserve every fact, number, unit, comparator, technical term, method order, condition, negation scope, citation anchor, evidence type and claim boundary.
3. Keep research states distinct: proposed, planned, expected, pending, untested, constructed example, participant self-report, observation, interpretation and completed result are not interchangeable.
4. Never add a fact, citation, mechanism, dataset, software result or completed activity to make the prose smoother.
5. If a source is missing, contradictory or too ambiguous to rewrite safely, keep the original or mark `needs author check`; do not guess.
6. Write `/app/output/result.json` early and update it after each meaningful stage. A partial honest result is better than a missing file.

## Files and dependencies

- `scripts/extract_targets.py`: resolves the Word file from the case, verifies its SHA-256, extracts numbered paragraphs, highlights, native comments, tables and context, then writes a placeholder result.
- `scripts/build_result.py`: validates `edits.json`, runs lexical invariant checks and writes `result.json` plus `result.md`.
- `config.json`: version, paths, budget and bilingual lexical check lists.
- `references/fidelity-protocol.md`: detailed diagnosis, protection and review rules.
- `references/ai-patterns.md`: fine-grained diagnostic taxonomy for staging, rhythm, inflation, defensive wording and Chinese/English AI tells.
- `references/examples.md`: short synthetic examples of diagnosis, rewriting and fidelity rows; these are illustrations, not case answers.

Python 3.8+ standard library only. No network, model-specific package or external service is required.

## Workflow

### 0. Extract and establish the contract

Run the extractor by its fixed Harbor path. If a local installation uses another root, substitute that root explicitly; do not rely on an unset `SKILL_DIR` variable.

```bash
python3 /skills/weekly-skill/scripts/extract_targets.py /input/case.json --work /app/work --out /app/output
```

If the fixed path is absent, use the submission path before doing anything else:

```bash
python3 /app/submission/scripts/extract_targets.py /input/case.json --work /app/work --out /app/output
```

Aim to finish in 12–18 tool calls: one extraction, two drafting writes for eight targets, one build, and only the fixes required by real errors. Read `/app/work/targets.json`, including `task_md_text`, `common_task_text`, `common_output_text`, `output_contract`, author requirements, locked spans, attached comments and case-specific instruction. The script has already written `/app/output/result.json`; keep it in place if later work is interrupted.

If the Word file is absent or unreadable, stop semantic drafting. Leave `status=unable_to_determine`, list the missing material and do not reconstruct text from the case summary. If no numbered targets are found but `fallback_candidates` contains highlighted/commented paragraphs, inspect them manually; assign an ID only when the source itself supplies it. Otherwise keep `unable_to_determine`.

### 1. Diagnose each target before rewriting

For every target, read the full paragraph, its highlight, its commission, and the previous/next context. Consult `references/ai-patterns.md` and identify the smallest set of moves that fixes the actual problem. Record the primary code in `pattern_code`; use `OTHER` only when no listed pattern fits.

| Problem | Preferred move |
|---|---|
| Stock opener or empty significance | Delete it and start with the real subject, action or finding. |
| Repeated trend, number or conclusion | State it once where the evidence is introduced; retain each distinct item. |
| Mechanical parallelism or signposting | Replace with the actual relation: order, condition, contrast, dependency or exception. |
| Abstract evaluation | Replace with the concrete proposition already present in the paragraph; if none exists, delete the evaluation. |
| Vague limitation or risk | Name the affected object or condition using only source terms; keep unmeasured consequences unmeasured. |
| Inflated evidence wording | Preserve the source proposition and claim strength; improve only syntax or information order. Unless scientific correction is explicitly commissioned, record the concern separately instead of deleting, weakening or strengthening the claim. |
| Over-generalisation | Restore the actual sample, setting or study boundary. |
| Already clear passage | Keep it verbatim when allowed, or make a light equivalent edit with a real improvement. |

Do not replace one stock phrase with another. Do not keep an inflated claim merely by negating it.

### 2. Draft all replacements in `/app/work/edits.json`

Draft from source propositions, not from an AI-word list. Reorder, merge or split those propositions when this improves clarity; delete only wording that carries no distinct proposition. The `replacement` value must contain only publishable paragraph prose—no target label, heading, advice, diagnosis, explanation or checklist. Put diagnosis in `issue`, editing moves in `change`, source-to-revision evidence in `fidelity`, and concerns in `review_note`/`review_flag`. This contract overrides any conflicting reference example or pattern wording.

Use one object per target. For eight targets, draft E01–E04 first, save `/app/work/edits.json`, then draft E05–E08 and save again. This keeps each response within budget and preserves partial work.

```json
{
  "E01": {
    "replacement": "Full drop-in paragraph text, without the E01 label.",
    "kept_unchanged": false,
    "pattern_code": "STAGING_NOT_BUT",
    "issue": "Specific pattern and where it occurs.",
    "change": "Move applied and what replaced it.",
    "fidelity_summary": {
      "fact_preserved": true,
      "evidence_preserved": true,
      "strength_preserved": true,
      "pending_review": false
    },
    "fidelity": [
      {
        "point": "research status",
        "original": "short verbatim source span",
        "revised": "short verbatim replacement span",
        "status": "preserved",
        "note": ""
      }
    ],
    "review_note": "Explanation of an intentional, source-faithful difference; empty if none.",
    "review_flag": "Actual author check needed; empty if none."
  }
}
```

Set `fidelity_summary` from the semantic review; use `null` rather than `true` when the source cannot support a judgement. `fidelity` should contain 1–4 rows per rewritten passage, preferably 2–4, selected from the protected points actually present: research status; objects/data/comparators; terms/definitions; method order/direction; citation ownership; shared premise/negation scope; evidence kind; claim strength/boundary. Quote short spans from both texts; whitespace differences are normalized by the builder. Allowed status values are `preserved`, `deleted (repeat)`, `deleted (stock phrasing)`, `bounded`, and `needs author check`.

### 3. Build and check

```bash
python3 /skills/weekly-skill/scripts/build_result.py --work /app/work --out /app/output
```

Use `/app/submission/scripts/build_result.py` if the fixed Harbor path is absent.

Fix real errors. Explain intentional lexical differences in `review_note`, for example when a repeated number is stated once or an exception is rephrased equivalently. Use `review_flag` only for a real author check. Do not silence a warning by deleting a necessary qualifier. After the builder, perform two passes: first a pattern sweep for residual AI tells, then a semantic pass for evidence type, comparison direction, negation scope and claim strength. Re-run the builder after any style edit.

The checker compares numbers, citations, codes, status/hedge/negation terms, locked spans, language, length, residual stock phrases and stronger-claim wording. These checks locate risk; they do not establish semantic fidelity. Complete the semantic comparison in the fidelity rows.

### 4. Deliver

`/app/output/result.json` must retain the unified outer fields:

- `case_id`
- `result`: scope, per-passage replacements and a flattened fidelity table
- `evidence`: source location, highlights, commission and context
- `status`: `success`, `partial`, `unable_to_determine` or `failed`, with the reason reflected in `uncertainties`
- `uncertainties`: missing material, contradictions, pending author checks and unexplained lexical differences; explained differences are kept in `result.review_notes`

`/app/output/result.md` is the readable companion. Do not add a revised `.docx` unless the host explicitly requests one; the required deliverable is replacement text plus the checklist.

## Budget and failure handling

- Reference budget: 64 model requests, 900 seconds, 16384 tokens per response including reasoning.
- Save after extraction and after each batch of edits. A fully delivered result with only explained differences may be `success`; unresolved warnings or pending reviews make it `partial`.
- Missing target: record it; never invent an ID or paragraph.
- Missing citation or number: restore it or mark the passage `needs author check`.
- Contradiction between highlight and source: follow the source and commission, and record the contradiction.
- Unsafe ambiguity: keep the original, set `kept_unchanged=true`, explain why, and mark the fidelity row `needs author check`.
- If the budget ends mid-run, keep completed passages, leave unfinished replacements empty, and set `status=partial` or `failed` as appropriate.

## Reuse

The workflow is language- and genre-independent. Author requirements in the Word requirement table or native comments override defaults; case-specific instructions override both. Any number of `E##` targets is supported. Use `--work` and `--out` to relocate artifacts. The scripts never modify the source Word file.
