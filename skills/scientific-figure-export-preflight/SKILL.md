---
name: scientific-artwork-export-preflight
description: "Export a supplied matplotlib figure to a required TIFF, PDF, or EPS technical specification, then independently inspect the real file and produce a truthful preflight.json and case-compliant result.json. Use when scientific artwork must meet physical size, DPI, color, compression, font, transparency, line-width, and file-size requirements. Not for inventing data, redesigning the science, or claiming untested software compatibility."
---

# Scientific artwork export and preflight

Export the actual file, inspect the actual file, and report only measurements that were really obtained.

## Runtime contract

- Inputs: a technical requirements JSON and a Python plotting script defining `make_figure()`.
- Fixed entry point: `export_artwork.py <要求.json> <作图脚本.py> <输出目录>`.
- Work locally; final artifacts go to the supplied output directory.
- The case `output_contract` is authoritative for `result.json`; use `scripts/build_result.py` after export.
- Scripts require Matplotlib. Pillow, pdfplumber, PyMuPDF, fontTools, and Ghostscript are optional probes/renderers; their absence must be reported, not hidden.

## Non-negotiable gates

1. **Real export.** Call the supplied `make_figure()` and save the requested TIFF/PDF/EPS. Do not return instructions only.
2. **Independent measurement.** `preflight.json` values come from reading the generated file, not from copying export parameters.
3. **No false compatibility.** Only claim an external application/renderer was tested when it actually ran; record tool and version.
4. **No fake resolution.** Never change a DPI tag or interpolate an image and call it native high resolution.
5. **Honest failure.** Unmeasurable or failed metrics are `pass: false` with a reason; `all_pass` is the logical AND of metric results.

## Procedure

### 1. Read the real inputs

Read the requirements JSON and plotting script. Confirm `file_name`, format, physical size, DPI, color mode, compression, font, transparency, line width, and file-size limit. If a field is absent, do not invent it.

### 2. Export

```bash
python3 "$SKILL_DIR/export_artwork.py" <要求.json> <作图脚本.py> <输出目录>
```

The script loads `make_figure()`, applies only the supplied technical settings, exports the file, runs independent format probes, and writes `preflight.json` plus an initial `result.json`.

### 3. Inspect preflight and render

Read `preflight.json`. For every metric confirm `required`, `measured`, `pass`, and `method`. When `require_render` is true, the script uses an available renderer and writes a preview; if no renderer exists, the metric fails/unverified rather than being marked passed.

Open the preview or exported file when a renderer is available. Check text completeness, edge clipping, font substitution, transparency, line weight, and overall layout. Record any unresolved visual issue in the result limitations.

### 4. Build the case result

```bash
python3 "$SKILL_DIR/scripts/build_result.py" \
  --case /input/case.json --output-dir <输出目录>
```

For mandatory result fields not recognized by the builder, provide truthful values:

```bash
--field 'field_name={"actual":"value"}'
```

Do not leave a mandatory field null or invent a value to satisfy the schema.

### 5. Final check

- The output filename and format match `file_name`.
- `preflight.json` has `required`, `measured`, `pass` per metric and a correct `all_pass`.
- `result.json` has `case_id` and all mandatory `output_contract` fields.
- Status is `success` only when all required metrics and visual checks pass; otherwise `partial`/`failed` with limits.

## Failure handling

| Condition | Required action |
|---|---|
| Missing `make_figure()` | Fail with a clear error; do not fabricate a figure. |
| Unsupported format | Fail; only TIFF/PDF/EPS are in scope. |
| Required metric cannot be measured | Record `measured: null`, `pass: false`, and the missing probe. |
| Renderer unavailable | Do not claim compatibility; keep render unverified/failed. |
| File too large or wrong size/DPI/color | Report the actual mismatch; do not patch metadata to hide it. |
| EPS transparency requested | Flatten transparent background before export and record the limitation; EPS has no native alpha. |
| Dynamic result field unknown | Supply a truthful `--field` value or mark partial with the missing field. |

## Package resources

- `export_artwork.py`: fixed CLI export and preflight orchestration.
- `scripts/preflight.py`: TIFF/PDF/EPS independent probes and optional rendering.
- `scripts/build_result.py`: dynamic `result.json` assembly.
- `scripts/contract.py`: case id and output-contract helpers.
- `scripts/package_qa.py`: text-package safety audit.
- `references/measurement-rules.md`: metric methods and truthfulness rules.
- `examples/`: synthetic plotting script and requirements only; no prepared outputs.
