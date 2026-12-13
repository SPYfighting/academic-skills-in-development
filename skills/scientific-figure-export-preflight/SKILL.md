---
name: scientific-artwork-export-preflight
description: "Export a supplied matplotlib figure to a required TIFF, PDF, or EPS technical specification, then independently inspect the real file and produce a truthful preflight.json and case-compliant result.json. Use when scientific artwork must meet physical size, DPI, color, compression, font, transparency, line-width, and file-size requirements. Not for inventing data, redesigning the science, or claiming untested software compatibility."
---

# Scientific artwork export and preflight

Export the actual file, inspect the actual file, and report only measurements that were really obtained.

## Runtime contract

- Inputs: a technical requirements JSON and a Python plotting script defining `make_figure()`. When the case declares `data_file`, resolve it relative to the requirements JSON, preserve a byte-identical snapshot, and hash it; never substitute unrelated prepared artwork.
- Fixed entry point: `export_artwork.py <要求.json> <作图脚本.py> <输出目录>`.
- Work locally; final artifacts go to the supplied output directory. The same Figure generates both the requested TIFF/PDF/EPS and a text-preserving editable SVG.
- The case `output_contract` is authoritative for `result.json`; use `scripts/build_result.py` after export. Real artifact/input hashes and the derivation chain are included automatically.
- Scripts require Matplotlib. Pillow, pdfplumber, PyMuPDF, fontTools, and Ghostscript are optional probes/renderers; their absence must be reported, not hidden.

## Non-negotiable gates

1. **Real derivation and export.** Call the supplied `make_figure()` on the actual case inputs and save the requested TIFF/PDF/EPS plus an editable SVG from that same Figure. Do not return instructions only or replace the case with example artwork.
2. **Traceable files.** Preserve declared raw data byte-for-byte, save plotting-supplied derived statistics when available, and hash the actual inputs/artifacts after generation. `result.json` must reference these real records.
3. **Independent measurement.** `preflight.json` values come from reading the generated file, not from copying export parameters.
4. **No false compatibility.** Only claim an external application/renderer was tested when it actually ran; record tool and version.
5. **No fake resolution.** Never change a DPI tag or interpolate an image and call it native high resolution.
6. **Honest failure.** Unmeasurable or failed metrics are `pass: false` with a reason; `all_pass` is the logical AND of metric results.

## Procedure

### 1. Read the real inputs

Read the requirements JSON and plotting script. Confirm `file_name`, format, physical size, DPI, color mode, compression, font, transparency, line width, and file-size limit. If a field is absent, do not invent it. If `data_file` is present, read that exact file in the plotting script and retain the declared data mapping/statistical definition; the bundled CSV example is synthetic and must never replace a real case input.

### 2. Export

```bash
python3 "$SKILL_DIR/export_artwork.py" <要求.json> <作图脚本.py> <输出目录>
```

The script loads `make_figure()`, applies only the supplied technical settings, exports the editable SVG and requested file from the same Figure, snapshots any declared raw data, saves `figure.derived_statistics` when supplied by the plotting script, and writes `run_manifest.json`. It then runs independent format probes and writes `preflight.json` plus an initial hash-linked `result.json`.

For the bundled representative example, `plotting_example.py` reads 24 CSV rows, computes eight arithmetic means, sample SD (`ddof=1`) and SEM (`SD/sqrt(n)`), and maps all raw points, mean lines, and SEM error bars. These are implementation fixtures, not scientific findings. A case without a separate data file remains valid: its supplied script is hashed as the figure-generation source, and no raw-data input is invented.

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

## Shared package preflight

```bash
python3 "$SKILL_DIR/scripts/preflight.py" --package "$SKILL_DIR" --smoke --report /app/work/preflight.json
```

This is the shared text-package audit plus five standard-library smoke assertions for requirement parsing, dynamic fields, known-answer SHA-256, real artifact hashing, and changed-byte detection. It does not replace the full representative export and independent numerical verification.

## Package resources

- `export_artwork.py`: fixed CLI data snapshot, same-Figure SVG/export, derived-statistics persistence, and preflight orchestration.
- `scripts/lineage.py`: actual input/output SHA-256, byte counts, run manifest, and derivation chain.
- `scripts/preflight.py`: TIFF/PDF/EPS independent probes and optional rendering.
- `scripts/build_result.py`: dynamic `result.json` assembly.
- `scripts/contract.py`: case id and output-contract helpers.
- `scripts/package_qa.py`: text-package safety audit.
- `references/measurement-rules.md`: metric methods and truthfulness rules.
- `examples/`: raw CSV, data-reading/statistical plotting script, and requirements only; no prepared outputs. `result.json` is generated at runtime and excluded from its own artifact hash list to avoid recursive self-hashing.
