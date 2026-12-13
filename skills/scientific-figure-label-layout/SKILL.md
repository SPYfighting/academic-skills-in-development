---
name: scientific-figure-label-layout
description: "Correct scientific-figure labels with input-bound exact text on a locked original canvas: replace only local text/vector objects, preserve every non-target pixel/object, verify dimensions and exact bilingual bindings after rendering, and deliver the actual image plus audits and result.json. Never translate, remove qualifiers, add languages, or substitute a generative whole-image redraw."
---

# Scientific figure exact-label layout

Produce an actual edited image by **canvas-locked local text rendering**. The v2 intervention over v1 is only the execution strategy: v1 allowed a generative whole-image edit; v2 preserves original non-target pixels/vector objects and rejects whole-image replacement. The v1 per-label ID / exact target / language binding and post-render comparison contract is unchanged.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, the actual source image, and `environment/resources.yaml` when present.
- Work in `/app/work`; final artifacts go under `/app/output`.
- Resolve `SKILL_DIR` in **every new shell**: prefer `/skills/weekly-skill`, fall back to `/app/submission` only when the main script is absent.
- Python scripts use the standard library. Built-in deterministic rendering supports SVG→SVG. PNG→PNG has built-in decoded-pixel auditing, but actual raster text drawing requires an available deterministic editor; do not assume Pillow, OCR, fonts, or another package exists.
- `local-render` defaults to a synthetic implementation fixture and its result remains `partial`. `--execution-mode official` records deterministic provenance but deliberately creates an `unreviewed` visual record until the agent opens and reviews the real final image.
- `mock-render` remains only a compatibility alias for the same local renderer, never a model call or official evidence.

## Non-negotiable gates

1. **Input-given text only.** Copy each `label_id`, `target_text`, and language binding verbatim. Never translate, paraphrase, simplify, correct terminology, or delete qualifiers to fit. Preserve explicit `\n` line breaks as characters; keep them distinct from automatic soft wraps.
2. **Exact language set.** `output_language` controls the render even when the task prompt uses another language. Render neither a missing nor an extra language.
3. **Locked canvas and local edit only.** Keep the original dimensions and coordinate system. Replace only target text objects/regions. Never return a generative whole-image redraw, a newly embedded whole-canvas copy, or a resized/reformatted substitute.
4. **Deterministic first.** Prefer direct SVG/vector editing or an actual deterministic raster text tool. A generative model is allowed only as an auxiliary background repair strictly inside a target region when deterministic cleanup cannot preserve the source. Composite that local patch deterministically onto the unchanged original; the final run must be deterministic and bind source/final hashes. A generative run whose output hash is the final image fails.
5. **Independent non-target audit.** For SVG, compare source/final canvas attributes and the complete DOM after excluding only target text objects; audit-only `data-non-target-id` bindings are ignored, while all other objects, attributes, paths, colors, transforms, and characters remain significant. For supported PNG, decode both files and require zero changed pixels outside declared target regions. Unsupported formats fail closed rather than bypassing the audit.
6. **Post-render comparison.** Open the returned image. For SVG, extract actual `<text data-label-id data-language>` nodes. Explicit target newlines must be recoverable from actual text or `data-break-before="explicit"`; `data-break-before="soft"` adds no newline. For raster, visually transcribe every actual label into hash-bound `rendered_labels.json`; do not copy the expected list without looking.
7. **Protect non-target content.** Check all protected IDs, non-target text, graphics, colors, and relations. For SVG, also bind actual non-target `<text>` nodes with `data-non-target-id` (or an expected `id`) and compare every character. Missing/changed characters, unknown IDs, and unclassified extra `<text>` fail. Target label nodes are excluded from the extra-text check.
8. **Fail honestly.** Missing deterministic tools, label mismatches, canvas/non-target drift, overflow/overlap, unbound review, or contract gaps block `success`.

## Procedure

### 1. Prepare the unchanged binding and measured layout

```text
python3 "$SKILL_DIR/scripts/label_layout.py" prepare \
  --case /input/case.json --input-dir /input --work-dir /app/work
```

Read `label_manifest.json`, `layout_plan.json`, `generation_prompt.md`, and `generation_request.json`. Confirm every target/language pair and qualifier is present and no overlap/overflow was reported. The standard-library Unicode-width estimate, exact ordered slices, font-size floor, explicit newline handling, protected-region checks, and per-label schema are the same as v1.

### 2. Render locally on the original canvas

For an SVG source whose target labels resolve uniquely by `data-label-id` or exact `source_text`:

```text
python3 "$SKILL_DIR/scripts/label_layout.py" local-render \
  --manifest /app/work/label_manifest.json --layout /app/work/layout_plan.json \
  --output-dir /app/output --execution-mode official
```

The renderer replaces each source target `<text>` in place with the exact bound target/language nodes. It leaves the canvas and every non-target object in the source DOM. It does not synthesize a new figure or embed the old whole canvas.

For PNG, use an available deterministic text/vector editor to change only the declared target regions on the original-size canvas. Record a `deterministic-raster` final run with `whole_image_replacement: false` and exact source/output hashes. The built-in validator independently decodes non-interlaced 8-bit PNG color types 0/2/3/4/6 and compares all pixels outside target regions. Other PNG encodings and JPEG/WebP currently require a validated deterministic extension; without one, report the limitation/failure rather than generating a replacement.

If local background repair is unavoidable, restrict any model-assisted patch to a target rectangle, retain original pixels everywhere else, and deterministically composite the patch onto the source. Record the auxiliary call truthfully, but never use its whole-image response as the final artifact.

### 3. Inspect and transcribe the actual render

Open the final image. Check every character, digit, unit, Greek letter, superscript/subscript, qualifier, language, line break, clipping, overflow, overlap, and non-target relation. For an official local render, replace the initial `unreviewed` record with observed review evidence.

Write `rendered_labels.json` from actual SVG DOM extraction or raster `agent-visual-transcription`, bound to the final image SHA-256. Include unexpected records too. Populate SVG `non_target_records` and `unexpected_text_records` from the actual DOM; validation independently re-reads it.

Write `visual_review.json` with the real `synthetic` state, `reviewer: "harness-agent"` for official review, final image hash, all manifest label/protected IDs, and explicit `non_target_preserved`, `overflow_free`, and `overlap_free` booleans. Record limitations truthfully. The canvas audit is necessary but does not replace visual font/layout review.

### 4. Validate and build dynamic result

Copy `label_manifest.json`, `layout_plan.json`, and `modification_notes.md` into `/app/output`, then run:

```text
python3 "$SKILL_DIR/scripts/label_layout.py" validate \
  --case /input/case.json --input-dir /input \
  --manifest /app/output/label_manifest.json --layout /app/output/layout_plan.json \
  --output-dir /app/output --image /app/output/<actual-image>
```

The validator writes `canvas_audit.json`, `label_audit.json`, `qa.json`, and dynamic `result.json`. It checks the authoritative v1 label contract, actual text, non-target text, real canvas dimensions, SVG objects or PNG pixels, deterministic final provenance, visual review, and case artifacts. A missing image or an `--image` outside the output directory still produces complete failed artifacts.

For an unrecognized mandatory result field, append `--field 'field_name={"actual":"value"}'`. Unknown fields otherwise remain null with `partial` and a limitation. Authoritative fields cannot be overridden. `--disable-label-gate` is only a controlled v0 comparison and is forbidden for official delivery.

### 5. Final acceptance

- The actual image exists, opens, has the source canvas dimensions, and matches all recorded hashes.
- Every expected label/language pair equals the input-given target exactly; no unexpected language or deleted qualifier exists.
- `canvas_audit.json.pass=true`: SVG non-target DOM is unchanged, or decoded PNG changes are confined to target regions.
- No overflow, overlap, non-target text damage, or visual relation damage remains.
- Final provenance is `deterministic-vector` or `deterministic-raster`, never a generative whole-image result.
- `label_audit.json`, `canvas_audit.json`, `visual_review.json`, `generation_runs.json`, `qa.json`, and dynamic `result.json` agree.
- `success` requires a nonsynthetic deterministic run, passed agent visual review and QA, and no material limitation. Synthetic fixtures always remain `partial`.

## Empty-directory smoke and dual installation paths

This packaged synthetic English fixture checks local rendering and validation; it is not an official case or effect result:

```bash
# preflight-smoke
set -eu
SKILL_DIR=/skills/weekly-skill
if [ ! -f "$SKILL_DIR/scripts/label_layout.py" ]; then
  SKILL_DIR=/app/submission
fi
export PYTHONDONTWRITEBYTECODE=1
python3 "$SKILL_DIR/scripts/label_layout.py" prepare --case /input/english_case/case.json --input-dir /input/english_case --work-dir /tmp/work_test/work
python3 "$SKILL_DIR/scripts/label_layout.py" local-render --manifest /tmp/work_test/work/label_manifest.json --layout /tmp/work_test/work/layout_plan.json --output-dir /tmp/work_test/output
python3 "$SKILL_DIR/scripts/label_layout.py" validate --case /input/english_case/case.json --input-dir /input/english_case --manifest /tmp/work_test/output/label_manifest.json --layout /tmp/work_test/output/layout_plan.json --output-dir /tmp/work_test/output
```

## Failure handling

| Condition | Required action |
|---|---|
| Target or language absent | Stop; never infer or translate it. |
| Character/qualifier/language/missing-label mismatch | Reject and identify the exact binding; repair locally if possible. |
| Canvas size, non-target object, or outside-target pixel changed | Reject; return to the original source and rerender only the target. |
| Whole-image generative result or protected-source wrapper | Reject even if its labels look correct. |
| Long label does not fit | Rewrap/reposition or reduce font within given limits; never delete content. |
| Font glyph missing or symbol distorted | Record failure and use only an allowed available deterministic font; never flatten scripts or replace `µ` with `u`. |
| Deterministic raster editor or supported pixel audit unavailable | Remain failed/partial with the limitation; never substitute a generative whole image. |
| Image missing or outside output directory | Write complete failed QA/result/canvas audit. |
| Dynamic result field unknown | Supply truthful `--field` or remain partial. |

## Package resources

- `scripts/label_layout.py`: unchanged v1 binding/layout/label gate plus v2 validation and dynamic result.
- `scripts/canvas_lock.py`: deterministic local SVG text replacement, full non-target SVG DOM audit, decoded PNG pixel audit.
- `scripts/contract.py`: safe paths, dynamic contracts, and hashes.
- `scripts/package_qa.py`: text-package/frontmatter audit.
- `references/`: exact-label, local-render, provenance, canvas, and visual-review rules.
- `schemas/label-manifest.schema.json`: unchanged normalized label contract documentation.
- `examples/`: synthetic English, bilingual, and scientific-symbol inputs only; no prepared answers or official results.
