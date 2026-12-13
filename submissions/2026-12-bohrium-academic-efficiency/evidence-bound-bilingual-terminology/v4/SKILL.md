---
name: evidence-bound-bilingual-terminology
description: "Audit, build, and maintain evidence-bound Chinese-English terminology libraries for a declared scientific subdomain. Use for C01 legacy-table audit, C02 new-library construction from source excerpts, or C03 maintenance with stable IDs, pending evidence, exact quotations, duplicate/source merging, change conservation, and QA. Not for inventing translations, padding term counts, replacing semantic review, or claiming online retrieval during an offline replay."
---

# Evidence-bound bilingual terminology

Build a terminology **ledger**, not an unsupported answer list. The Agent reads a frozen source-only `input.json` and independently records semantic judgments in `curation.json`; the standard-library scripts deterministically generate and check the linked artifacts.

## Fixed installation and entry point

Use the installed Skill directory, with the two supported locations:

```bash
if [ -d /skills/weekly-skill ]; then SKILL_DIR=/skills/weekly-skill; else SKILL_DIR=/app/submission; fi
```

Run a frozen case without network access:

```bash
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/input.json --curation /input/curation.json --revision-requests /input/revision-requests.json --output /app/output
python3 "$SKILL_DIR/scripts/qa.py" --case-dir /app/output --input /input/input.json --curation /input/curation.json --revision-requests /input/revision-requests.json
```

The only empty-directory smoke block is:

```bash
# preflight-smoke
if [ -z "${SKILL_DIR:-}" ]; then
  if [ -d /skills/weekly-skill ]; then SKILL_DIR=/skills/weekly-skill; else SKILL_DIR=/app/submission; fi
fi
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/smoke-input.json --curation /input/smoke-curation.json --output /app/output
```

## Scope and inputs

The validated public domain is **单细胞转录组数据整合与细胞类型注释 / single-cell transcriptome data integration and cell type annotation**. The method is reusable in another declared domain only after replacing and semantically reviewing its sources and candidates; do not reuse the single-cell answers elsewhere.

Required public input sections:

- `case_id`, `mode` (`C01`, `C02`, or `C03`), domain, concept themes, library version and freeze date;
- source metadata, DOI URL, access status, actual read scope, and stored short excerpts with locators;
- C01 additionally contains the legacy table and its audit operations. C03 contains the immutable legacy table, sources/evidence and raw change requests, but no final `outcome`, `merges`, `source_merges` or `revisions`.

**C02 `input.json` is source-only and contains no candidates, Chinese-English answer table, ready-made definitions, evidence-to-term links or revision plan.** After actually reading it, the Agent independently writes a separate `curation.json` containing candidates with stable IDs, Chinese/English names, definitions, boundaries, aliases, evidence IDs and collection/pending state, plus evidence records linking term, source and exact excerpt. This initial curation must not contain `revisions`. Supply it via `--curation` for deterministic replay. C01 runs from its self-contained legacy input. C03 requires a separate revision-free `maintenance-curation.json` written after Agent reading; it records decisions and request outcomes without replacing the immutable legacy candidates/evidence.

The script does **not** autonomously search the literature or infer a bilingual definition from keyword co-occurrence. Online research, if allowed, is a separate Agent step completed before the source-only input is frozen. Semantic reading and curation follow the freeze; an offline deterministic replay uses only the embedded excerpts and the preserved curation snapshot.

## Procedure

### 1. Freeze and inspect

Declare the narrow domain, concept themes, target quantity and network conditions. Record the input hash. Read each source only to the extent actually accessible. Use `missing`, `unread`, `access_failed`, and `concept_mismatch` precisely; `read` means only the recorded range was read.

### 2. Curate candidates and evidence

For every candidate, separate the stable ID from its display names. Record a short verbatim quotation, `source_id`, `excerpt_id`, a specific locator such as `Abstract sentence 1` or a named Methods paragraph, and the actual reading range. Mark `abstract_direct` versus `full_text_direct`.

Write definitions as source-backed paraphrases, not as quotations. State method-specific limits, input/output type, assumptions, and distinctions from neighboring concepts. A Chinese label with an actually read Chinese quotation containing the complete canonical name may be marked `direct_chinese_usage`; otherwise mark it explicitly as `工作译名` / `working_translation` and retain the limitation or pending state. English concept evidence and alias-only/context-only Chinese quotations do not prove the canonical Chinese name.

If the English concept, Chinese correspondence, definition or boundary cannot be supported, put it in `pending`; never pad the table to reach the target.

### 3. Select the C01/C02/C03 path

| Path | Required behavior |
|---|---|
| C01 old-table audit | Preserve the original input and IDs; audit each row, record issues and revisions, merge only conceptually identical duplicates, and retain unsupported rows as pending. Identify self-created versus organizer fixtures. |
| C02 new library | Build from actual source contexts, not a prepared bilingual answer key. Run the revision-free curation once and preserve that first raw output; actually review raw, then write a separate hash-bound `revision-requests.json` and apply it. Never simulate raw by skipping a preloaded revision plan. |
| C03 maintenance | Freeze a request-only input with no final outcomes/merges/revisions. After actually reading the legacy rows, sources and evidence, independently write maintenance curation. Run the first revision-free raw; review it; only then create hash-bound revisions and final. Preserve stable IDs, merge targets and old IDs, deduplicate same-DOI entrances, and leave missing additions pending. |

### 4. Generate the complete ledger

The run writes:

`terms.json`, `pending.json`, `sources.json`, `evidence.json`, `changes.json`, `run-log.json`, `summary.md`, and a smoke-compatible `result.json`.

To preserve the real C02 chain, first run the revision-free Agent curation. Then stop, read the raw ledgers, and only afterward create `revision-requests.json` with `input_sha256`, `curation_sha256`, `raw_terms_sha256`, `raw_changes_sha256`, and `raw_run_log_sha256`:

```bash
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/input.json --curation /input/curation.json --output /app/work/raw-output
# Actual Agent semantic review of raw-output happens here.
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/input.json --curation /input/curation.json --revision-requests /input/revision-requests.json --output /app/output
```

The first run has `revision_policy: none_declared_initial_build`; it is not a skip flag. The final run has `revision_policy: applied`, records the external request hash, and preserves every changed field's old/new values. QA recomputes all five binding hashes and fails closed on substitution. Post-raw evidence-only augmentation may use the same request file's `source_additions`, `evidence_additions`, `evidence_revisions`, and term revisions; these are deterministically logged and do not rewrite the public input, initial curation, or raw output.

C03 uses the same order with its request-only input and independent maintenance curation:

```bash
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/C03-input.json --curation /input/maintenance-curation.json --output /app/work/C03-raw
# Actual Agent review of C03-raw precedes maintenance-revisions.json.
python3 "$SKILL_DIR/scripts/terminology.py" --input /input/C03-input.json --curation /input/maintenance-curation.json --revision-requests /input/maintenance-revisions.json --output /app/output
```

For C03, QA also rejects prewritten input outcomes/merges/revisions, missing independent curation, curation that replaces legacy candidates/evidence, a wrong raw stage, or a raw log that already applied revisions.

### 5. Run QA and interpret it correctly

```bash
python3 "$SKILL_DIR/scripts/qa.py" --case-dir /app/output --input /input/input.json --curation /input/curation.json --revision-requests /input/revision-requests.json --json /app/work/qa-report.json
```

QA fails on dangling term/evidence/source links, malformed or duplicate stable IDs, unmerged duplicate canonical names, absent pending reasons, non-read evidence sources, non-DOI-URL citations, quotations not found in the stored excerpt, missing merge destinations, request omissions, input-hash mismatch, or broken term/source conservation. For `direct_chinese_usage`, QA additionally requires a linked `zh_name` quotation containing the complete canonical Chinese name; working translations must be explicitly marked `工作译名`.

`ok: true` is structural and quotation-consistency evidence only. It is not proof of semantic correctness, full-text review, domain coverage, or quality/efficiency improvement. Pending items make the case result `partial` even when QA passes.

## Failure handling

- Missing input or malformed JSON: stop nonzero; do not create a plausible substitute.
- Unsupported candidate: retain it in `pending.json` with attempted scope and required action.
- Duplicate word forms: merge only with a concept-based reason and evidence; preserve old ID and target ID.
- Same paper, multiple entrances: retain entrance aliases under one canonical DOI source.
- Abstract only/paywall: report the abstract scope; never supplement full-text details from memory.
- Invalid quotation or broken relation: QA exits nonzero; correct the source/candidate input and rerun rather than editing only the final JSON.
- No fair A/B with identical input, model, tools and budget: make no gain claim.

## Package map and public evidence

- `scripts/terminology.py`: C01/C02/C03 build, maintenance, raw/final snapshots and run records.
- `scripts/qa.py`: standalone fail-closed relational and quotation QA.
- `references/schema.md`: field and state contract.
- `references/evidence-rules.md`: semantic review and evidence-strength rules.
- Root source-only `input.json`: frozen public C02 task with no answer table.
- Root `curation.json`: the Agent's independent first-pass semantic intermediate, without revisions.
- Root `revision-requests.json`: the original three post-raw semantic revisions, the v3 hash-bound Chinese-evidence augmentation, and the v4 T007-only completion (two additional sources, five evidence records and one pending→collected revision), all bound to the exact unchanged input, curation and raw artifacts. T007's Chinese canonical name remains an explicitly marked working translation.
- `raw-output/`: actual first Agent C02 build with no revisions and no skip flag.
- `cases/C01/`: frozen self-created audit input and actual output.
- `cases/C03/input.json`: immutable legacy/sources/evidence and six requests without final answers; `cases/C03/output/`: post-review final.
- Task-workspace `work/C03-maintenance/`: independent maintenance curation, actual first raw, post-raw revisions and raw QA; `work/agent-maintenance-session.md`: reading and decision order. These process files stay outside the 50-file package.
- `examples/smoke-input.json`: one-term installation test, explicitly not an accumulation result.
