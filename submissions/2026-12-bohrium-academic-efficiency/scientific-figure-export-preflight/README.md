# Scientific artwork export and preflight

A text-only Skill for exporting a supplied matplotlib figure to a technical TIFF/PDF/EPS specification and independently checking the real output.

## Quick start

```bash
python3 export_artwork.py requirements.json plotting.py output_dir
python3 scripts/build_result.py --case /input/case.json --output-dir output_dir
```

Add truthful `--field 'name={"value":...}'` overrides for mandatory result fields not recognized by the builder.

## Outputs

- The requested TIFF/PDF/EPS.
- `preflight.json` with per-metric `required`, `measured`, `pass`, `method`, and `all_pass`.
- `result.json` with `case_id`, status, outputs, preflight link, limitations, and dynamic contract fields.
- Optional rendered preview when a real renderer is available and required.

## Dependencies

Matplotlib is required. Pillow, pdfplumber, PyMuPDF, fontTools, and Ghostscript are optional and discovered at runtime. Missing probes are reported as unverified; they are never treated as passed.

## Boundaries

- Does not create or reinterpret scientific data.
- Does not patch metadata or interpolate images to fake compliance.
- Does not claim external software compatibility without running that software.
- Does not include prepared runtime outputs in the Skill package.
