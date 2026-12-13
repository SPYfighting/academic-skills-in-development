---
name: scientific-figure-label-layout
description: "Correct scientific-figure labels with input-bound exact text on a locked original canvas: edit local SVG objects or draw RGB/RGBA PNG text with explicit local fonts inside user target boxes, preserve every non-target pixel/object and color mode, verify exact bilingual bindings after rendering, and deliver the actual image plus audits and result.json. Never translate, remove qualifiers, add languages, claim lossy JPEG pixel locks, or substitute a generative whole-image redraw."
---

# Scientific figure exact-label layout

Produce an actual edited image by **canvas-locked local text rendering**. The v3 intervention over the 97-point v2 baseline is only built-in deterministic raster text drawing. The v1 per-label ID / exact target / language binding and v2 SVG path are unchanged.

## Runtime contract

- Read `/input/case.json`, `/input/task.md`, the actual source image, and `environment/resources.yaml` when present.
- Work in `/app/work`; final artifacts go under `/app/output`.
- Resolve `SKILL_DIR` in **every new shell**: prefer `/skills/weekly-skill`, fall back to `/app/submission` only when the main script is absent.
- Python SVG and audit scripts use the standard library. Built-in RGB/RGBA PNG drawing additionally requires Pillow from `requirements-raster.txt` and an explicit existing local TTF/OTF/TTC `font.path`. Do not assume either exists; missing support returns a failed/partial state, never a fabricated success.
- `local-render` defaults to a synthetic implementation fixture and its result remains `partial`. `--execution-mode official` records deterministic provenance but deliberately creates an `unreviewed` visual record until the agent opens and reviews the real final image.
- `mock-render` remains only a compatibility alias for the same local renderer, never a model call or official evidence.

## Non-negotiable gates

1. **Input-given text only.** Copy each `label_id`, `target_text`, and language binding verbatim. Never translate, paraphrase, simplify, correct terminology, or delete qualifiers to fit. Preserve explicit `\n` line breaks as characters; keep them distinct from automatic soft wraps.
2. **Exact language set.** `output_language` controls the render even when the task prompt uses another language. Render neither a missing nor an extra language.
3. **Locked canvas, mode, and local edit only.** Keep original dimensions, coordinate system, and raster color mode. Replace only target text objects/regions. Never return a generative whole-image redraw, a newly embedded whole-canvas copy, or a resized/reformatted substitute.
4. **Deterministic first.** Use direct SVG editing or the built-in local-font PNG renderer. A generative model is allowed only as auxiliary background repair strictly inside a target region when deterministic cleanup cannot preserve the source. Composite that local patch deterministically onto the unchanged original; the final run must be deterministic and bind source/final hashes. A generative run whose output hash is the final image fails.
5. **Independent non-target audit.** For SVG, compare source/final canvas attributes and the complete DOM after excluding only target text objects. For supported PNG, decode both files, require identical encoded color mode and dimensions, and compare every pixel outside declared target regions. Unsupported formats fail closed rather than bypassing the audit.
6. **Post-render comparison.** Open the returned image. For SVG, extract actual `<text data-label-id data-language>` nodes. For official raster, visually transcribe every actual label into hash-bound `rendered_labels.json` using `method: "agent-visual-transcription"`; do not copy the expected list without looking. The renderer's `deterministic-raster-command` method is accepted only for synthetic implementation fixtures.
7. **Protect non-target content.** Check all protected IDs, non-target text, graphics, colors, and relations. For SVG, also compare actual non-target text characters and reject extra unclassified text. For PNG, zero outside-target changes is necessary but does not protect graphics inside an editable box; declare protected regions and inspect them visually.
8. **Fail honestly.** Missing deterministic tools/fonts/glyphs, label mismatches, canvas/mode/non-target drift, overflow/overlap, unbound review, JPEG re-encoding, or contract gaps block `success`.

## Procedure

### 1. Prepare the unchanged binding and measured layout

```text
python3 "$SKILL_DIR/scripts/label_layout.py" prepare \
  --case /input/case.json --input-dir /input --work-dir /app/work
```

Read `label_manifest.json`, `layout_plan.json`, `generation_prompt.md`, and `generation_request.json`. Confirm every target/language pair and qualifier is present and no overlap/overflow was reported. The standard-library Unicode-width estimate, exact ordered slices, font-size floor, explicit newline handling, protected-region checks, and per-label schema remain the same. A raster label adds only optional local font evidence:

```json
{"family":"Noto Sans SC","path":"/path/to/NotoSansSC.ttf","size":26,"min_size":18}
```

The path must exist and be nonempty. Preparation records its SHA-256; later font changes invalidate the binding.

### 2. Render locally on the original canvas

For SVG, use the unchanged v2 command and unique `data-label-id` or exact `source_text` binding:

```text
python3 "$SKILL_DIR/scripts/label_layout.py" local-render \
  --manifest /app/work/label_manifest.json --layout /app/work/layout_plan.json \
  --output-dir /app/output --execution-mode official
```

The SVG renderer replaces each source target `<text>` in place and leaves every non-target object in the source DOM.

For RGB/RGBA PNG, the same command invokes Pillow with the explicit local font. It erases old target content only in each user rectangle, draws exact lines on transparent per-language tiles, checks actual glyph bounds, and alpha-pastes the tiles so antialiasing cannot spill outside the target. The output must be `.png`. The encoded RGB/RGBA mode and dimensions are audited after saving. Each target text's Unicode codepoints are checked against the font `cmap`; missing glyphs fail before a final image is claimed.

Current raster limits are explicit: nonrotated labels only; solid box background fill; no arbitrary external mask or rich-text layout. If these do not fit the case, remain failed/partial. If local background repair is unavoidable, restrict any model-assisted patch to a target rectangle and deterministically composite it onto the source; never use the whole-image response as the final artifact.

**JPEG policy:** built-in rendering and canvas audit reject JPEG. Ordinary lossy re-encoding can change non-target pixels, so no pixel-lock pass is claimed. Use a lossless PNG source or a separately audited lossless JPEG patch workflow; the latter is not included.

### 3. Inspect and transcribe the actual render

Open the final image. Check every character, digit, unit, Greek letter, superscript/subscript, qualifier, language, line break, clipping, overflow, overlap, color mode, and non-target relation. For an official local render, replace the initial `unreviewed` record with observed review evidence.

Write `rendered_labels.json` from actual SVG DOM extraction or official raster `agent-visual-transcription`, bound to the final image SHA-256. Include unexpected records too. A renderer's command record is not visual transcription or OCR.

Write `visual_review.json` with the real `synthetic` state, `reviewer: "harness-agent"` for official review, final image hash, all manifest label/protected IDs, and explicit `non_target_preserved`, `overflow_free`, and `overlap_free` booleans. Record limitations truthfully. The canvas audit is necessary but does not replace visual font/layout review.

### 4. Validate and build dynamic result

Copy `label_manifest.json`, `layout_plan.json`, and `modification_notes.md` into `/app/output`, then run:

```text
python3 "$SKILL_DIR/scripts/label_layout.py" validate \
  --case /input/case.json --input-dir /input \
  --manifest /app/output/label_manifest.json --layout /app/output/layout_plan.json \
  --output-dir /app/output --image /app/output/<actual-image>
```

The validator writes `canvas_audit.json`, `label_audit.json`, `qa.json`, and dynamic `result.json`. It checks the authoritative v1 label contract, actual text, non-target text, real canvas dimensions, PNG color mode, SVG objects or outside-target PNG pixels, deterministic final provenance, visual review, and case artifacts. A missing image or an `--image` outside the output directory still produces complete failed artifacts.

For an unrecognized mandatory result field, append `--field 'field_name={"actual":"value"}'`. Unknown fields otherwise remain null with `partial` and a limitation. Authoritative fields cannot be overridden. `--disable-label-gate` is only a controlled v0 comparison and is forbidden for official delivery.

### 5. Final acceptance

- The actual image exists, opens, has source canvas dimensions and supported source color mode, and matches all recorded hashes.
- Every expected label/language pair equals the input-given target exactly; no unexpected language, missing glyph, or deleted qualifier exists.
- `canvas_audit.json.pass=true`: SVG non-target DOM is unchanged, or decoded PNG changes are confined to target regions with identical RGB/RGBA mode.
- No overflow, overlap, non-target text damage, or visual relation damage remains.
- Final provenance is `deterministic-vector` or `deterministic-raster`, never a generative whole-image result.
- `label_audit.json`, `canvas_audit.json`, `visual_review.json`, `generation_runs.json`, `qa.json`, and dynamic `result.json` agree.
- `success` requires a nonsynthetic deterministic run, passed agent visual review/transcription and QA, and no material limitation. Synthetic fixtures always remain `partial`.

## Empty-directory smoke and dual installation paths

This packaged synthetic English SVG fixture checks the unchanged standard-library path; it does not require Pillow and is not an official case or raster effect result:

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
| Canvas size, color mode, non-target object, or outside-target pixel changed | Reject; return to the original source and rerender only the target. |
| Whole-image generative result or protected-source wrapper | Reject even if its labels look correct. |
| Long label or actual font bounds do not fit | Rewrap/reposition or reduce font within given limits; never delete or clip content. |
| Font/path/cmap unavailable or required glyph missing | Fail with the binding/codepoint; choose only an allowed existing local font and rerun. Never render a silent box or replace `µ` with `u`. |
| Pillow unavailable | Install only the pinned reproducible dependency when authorized, otherwise remain failed/partial; SVG can continue without it. |
| JPEG or unsupported raster format/mode/rotation | Refuse built-in rendering; do not claim pixel lock or substitute a generated whole image. |
| Image missing or outside output directory | Write complete failed QA/result/canvas audit. |
| Dynamic result field unknown | Supply truthful `--field` or remain partial. |

## Package resources

- `scripts/label_layout.py`: unchanged v1 binding/layout/label gate, v2 SVG path, and v3 raster-aware validation.
- `scripts/canvas_lock.py`: deterministic local SVG replacement, local-font boxed PNG rendering, Unicode cmap/glyph checks, full SVG DOM audit, and decoded PNG pixel/mode audit.
- `requirements-raster.txt`: pinned optional Pillow dependency for the tested PNG path.
- `scripts/contract.py`: safe paths, dynamic contracts, and hashes.
- `scripts/package_qa.py`: text-package/frontmatter audit.
- `references/`: exact-label, local-render, provenance, canvas, and visual-review rules.
- `schemas/label-manifest.schema.json`: normalized contract plus optional hash-bound local font fields.
- `examples/`: synthetic English, bilingual, and scientific-symbol SVG inputs only; no prepared answers or official results.
