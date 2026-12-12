---
name: scientific-figure-label-layout
description: "Correct scientific-figure labels using only input-given label IDs, exact target strings, and language bindings; call the real Harness image edit tool, preserve non-target graphics, measure overflow/overlap, transcribe every rendered label for post-render comparison, and deliver the actual image plus label audit and case-compliant result.json. Use for English, Chinese, or input-bounded bilingual label correction. Never translate, remove qualifiers, add languages, or claim success from a local mock."
---

# Scientific figure exact-label layout

Produce an actual edited image. The v1 addition over v0 is only the **per-label ID / exact target / language binding and post-render comparison gate**; image tools, layout measurement, non-target review, and output assembly remain the same.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, the actual source image, and `environment/resources.yaml` when present.
- Work in `/app/work`; final artifacts go under `/app/output`.
- Resolve `SKILL_DIR` in **every new shell**: prefer `/skills/weekly-skill`, fall back to `/app/submission` only when the main script is absent.
- Python scripts use the standard library. The Harness image tool and its schema are discovered at runtime; no package or OCR dependency is assumed.
- `mock-render` is only a synthetic implementation fixture. It never counts as an official model call and its result must remain `partial`.

## Non-negotiable gates

1. **Input-given text only.** Copy each `label_id`, `target_text`, and language binding verbatim. Never translate, paraphrase, simplify, correct terminology, or delete qualifiers to fit. Preserve explicit `\n` line breaks as characters; keep them distinct from automatic soft wraps.
2. **Exact language set.** `output_language` controls the render even when the task prompt uses another language. Render neither a missing nor an extra language.
3. **Real image edit.** Discover and call the actual Harness image tool with the real source and the complete label contract. Use the returned image; a prompt is not an artifact.
4. **Post-render comparison.** Open the returned image. For SVG, extract actual `<text data-label-id data-language>` nodes. Explicit target newlines must be recoverable from actual text or `data-break-before="explicit"`; `data-break-before="soft"` adds no newline during comparison. For raster, visually transcribe every actual label into hash-bound `rendered_labels.json`; do not copy the expected list without looking.
5. **Protect non-target content.** Check all protected IDs, non-target text, graphics, colors, and relations. For SVG, bind actual non-target `<text>` nodes with `data-non-target-id` (or an expected `id`) and compare every character. Missing nodes/characters, changed characters, unknown IDs, and every unclassified extra `<text>` node fail; target label nodes are excluded from the extra-text check. Layout estimates and visual booleans do not replace these SVG DOM checks or visual inspection.
6. **Fail honestly.** Missing tools, label mismatches, overflow/overlap, non-target damage, unbound review, or contract gaps block `success`.

## Procedure

### 1. Prepare the binding and measured layout

Use this canonical command form after shell initialization:

```text
python3 "$SKILL_DIR/scripts/label_layout.py" prepare \
  --case /input/case.json --input-dir /input --work-dir /app/work
```

Read `label_manifest.json`, `layout_plan.json`, `generation_prompt.md`, and `generation_request.json`. Confirm every target/language pair is present, every qualifier occurs in its given target, and no overlap/overflow was reported. If a case-specific wrapper is not recognized, adapt extraction only; never invent a translation or target string.

The layout uses a standard-library Unicode-width estimate, exact ordered text slices, font-size reduction only to the given minimum, and pairwise/protected-region checks. It preserves all characters across soft wraps and retains explicit input newlines. The synthetic SVG marks each tspan break as `explicit`, `soft`, or `none`; extraction restores only explicit breaks. Font appearance and clipping still require visual review.

### 2. Call the real Harness image tool

Read `references/model-call.md`. Supply the actual source image, output language, every exact target/language pair, protected IDs/text, and the measured layout. Request one complete edited image, English/Chinese/bilingual only as bound.

Save the returned image at the case-required output path. Write `/app/output/generation_runs.json` from observed tool evidence, including `tool`, `tool_type: "harness-image"`, `synthetic: false`, actual source/output SHA-256 values, and `request_id` only if reported. Do not invent model or request metadata.

### 3. Inspect and transcribe the actual render

Open the returned image. Check each character, digit, unit, Greek letter, superscript/subscript, qualifier, language, line break, clipping, overflow, overlap, and all non-target content.

Write `rendered_labels.json` with `method: "agent-visual-transcription"`, the final `image_sha256`, and one record per **actually observed** `label_id` / `language` / `actual_text`. Include unexpected records too: the gate must be able to reject extra languages. For SVG, use actual DOM extraction instead of visual transcription. Populate `non_target_records` and `unexpected_text_records` from the actual SVG; the validator independently re-reads the SVG and rejects sidecar drift.

Write `visual_review.json` with `synthetic: false`, `reviewer: "harness-agent"`, final image hash, all manifest label/protected IDs, and explicit `non_target_preserved`, `overflow_free`, and `overlap_free` booleans. Record unresolved limitations truthfully. Repair and review again within budget when possible.

### 4. Validate and build dynamic result

```text
python3 "$SKILL_DIR/scripts/label_layout.py" validate \
  --case /input/case.json --input-dir /input \
  --manifest /app/output/label_manifest.json --layout /app/output/layout_plan.json \
  --output-dir /app/output --image /app/output/<actual-image>
```

Copy `label_manifest.json`, `layout_plan.json`, and `modification_notes.md` into `/app/output` first. The validator reads actual SVG target and non-target text or the hash-bound raster transcription, checks real-tool provenance and visual review, writes `label_audit.json` / `qa.json`, and assembles `result.json` from the case `output_contract`. A missing image or an `--image` outside the output directory still produces complete `label_audit.json`, `qa.json`, and `result.json` with `status: "failed"`; external image paths are reported without being listed as packaged outputs.

For an unrecognized mandatory result field, append `--field 'field_name={"actual":"value"}'`. Unknown fields otherwise remain null with `partial` and a limitation. Authoritative fields such as `case_id`, `status`, `outputs`, and `image_file` cannot be overridden.

`--disable-label-gate` exists only for the controlled local v0 comparison. Never use it to deliver an official case.

### 5. Final acceptance

- The real returned image exists, opens, and matches the recorded hash.
- Every expected label/language pair was compared after rendering; actual text equals the input-given target exactly.
- No unexpected language, missing label, deleted qualifier, overflow, overlap, or non-target damage remains.
- `label_audit.json`, `visual_review.json`, `generation_runs.json`, `qa.json`, and dynamic `result.json` exist and agree.
- `success` requires a real Harness run, passed visual review and QA, and no material limitation. Synthetic runs are always `partial`; unresolved real limitations are not hidden.

## Empty-directory smoke and dual installation paths

The following block is also the required shell initializer pattern. It uses only the packaged synthetic English example and therefore produces a partial result, not a real model run:

```bash
# preflight-smoke
set -eu
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/label_layout.py" ]; then
  SKILL_DIR=/app/submission
fi
export PYTHONDONTWRITEBYTECODE=1
python3 "$SKILL_DIR/scripts/label_layout.py" prepare --case /input/english_case/case.json --input-dir /input/english_case --work-dir /tmp/work_test/work
python3 "$SKILL_DIR/scripts/label_layout.py" mock-render --manifest /tmp/work_test/work/label_manifest.json --layout /tmp/work_test/work/layout_plan.json --output-dir /tmp/work_test/output
python3 "$SKILL_DIR/scripts/label_layout.py" validate --case /input/english_case/case.json --input-dir /input/english_case --manifest /tmp/work_test/output/label_manifest.json --layout /tmp/work_test/output/layout_plan.json --output-dir /tmp/work_test/output
```

## Failure handling

| Condition | Required action |
|---|---|
| Target or language absent | Stop; never infer or translate it. |
| Character/qualifier/language/missing-label mismatch | Reject the render, identify the exact binding, repair if budget allows. |
| Long label does not fit | Rewrap/reposition or reduce font within given limits; never delete content. |
| Font glyph missing or symbol distorted | Record failure and use only an allowed available font; do not substitute `u` for `µ` or flatten scripts. |
| Non-target text/graphic/relation changed | Reject or repair; preserve original content. SVG text comparison is character-exact and rejects omitted/changed/extra text. |
| Image missing or outside output directory | Write complete failed QA/result files; never discard results because of a path or uninitialized-variable exception. |
| Raster transcription unavailable | Keep unverified/partial or failed; source strings alone cannot pass. |
| Real image tool unavailable | Record the limitation; never replace it with mock in an official run. |
| Dynamic result field unknown | Supply truthful `--field` or remain partial. |

## Package resources

- `scripts/label_layout.py`: binding, measurement, generation request, synthetic mock, post-render gate, QA, dynamic result.
- `scripts/contract.py`: safe paths, case IDs, required artifacts/fields, dotted fields, hashes.
- `scripts/package_qa.py`: text-package and frontmatter audit.
- `references/`: exact-label, real-tool, and visual-review rules.
- `schemas/label-manifest.schema.json`: normalized contract documentation.
- `examples/`: synthetic English, bilingual, and scientific-symbol inputs only; no prepared answers.
