# Scientific artwork export and preflight

A text-only Skill for deriving artwork from the actual supplied plotting inputs, exporting the same matplotlib Figure to an editable SVG and technical TIFF/PDF/EPS, independently checking the real output, and linking every result artifact to its measured SHA-256.

Version/tag: `scientific-figure-export-preflight-v1.1.0` (v2 local branch; not published by this task).

## Quick start

```bash
python3 export_artwork.py requirements.json plotting.py output_dir
python3 scripts/build_result.py --case /input/case.json --output-dir output_dir
```

Add truthful `--field 'name={"value":...}'` overrides for mandatory result fields not recognized by the builder.

## Outputs

- The requested TIFF/PDF/EPS and a text-preserving editable `<stem>.source.svg` generated from the same Figure.
- A byte-identical `source_data.csv` snapshot when `data_file` is declared; `derived_statistics.csv` when the script supplies `figure.derived_statistics`.
- `run_manifest.json` binding requirements, plotting script, and optional raw-data hashes.
- `preflight.json` with per-metric `required`, `measured`, `pass`, `method`, and `all_pass`.
- `result.json` with `case_id`, status, real `artifacts` (`path/bytes/sha256`), verified `inputs`, ordered `lineage`, preflight link, limitations, and dynamic contract fields. The result excludes its own hash by design.
- Optional rendered preview when a real renderer is available and required.

The included example reads `examples/raw_data.csv` (24 synthetic representative rows), computes eight means/sample SD/SEM values, and plots raw points plus mean ± SEM. It is not experimental evidence, official input, or a substitute for a hidden case.

## Shared preflight

```bash
python3 scripts/preflight.py --package . --smoke --report preflight-smoke.json
```

The smoke report covers package integrity and lineage helpers only; run the full example separately to generate artwork.

## Dependencies

Matplotlib is required. Pillow, pdfplumber, PyMuPDF, fontTools, and Ghostscript are optional and discovered at runtime. Missing probes are reported as unverified; they are never treated as passed.

## Boundaries

- Does not invent, replace, or reinterpret case scientific data; bundled representative numbers are explicitly synthetic fixtures.
- Does not patch metadata or interpolate images to fake compliance.
- Does not claim external software compatibility without running that software.
- Does not include prepared runtime outputs in the Skill package.
