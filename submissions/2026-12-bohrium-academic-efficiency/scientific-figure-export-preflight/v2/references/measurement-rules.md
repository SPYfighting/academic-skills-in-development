# Measurement rules

## TIFF

- Format: Pillow `Image.format`.
- Pixel dimensions: `Image.size`.
- DPI: TIFF resolution tags via Pillow `info["dpi"]`.
- Physical size: pixels divided by measured DPI; convert inches to mm only when required.
- Color mode: `Image.mode`.
- Compression: TIFF `Compression` tag.
- Transparency: alpha band or transparency info.
- File size: filesystem byte count.
- Render: Pillow decode plus nonblank preview when required.

## PDF

- Format: `%PDF-` header.
- Page size: `/MediaBox` points divided by 72.
- Color: `/DeviceRGB`, `/DeviceCMYK`, `/DeviceGray` operators.
- Compression: `/Filter` entries.
- Fonts: `/BaseFont` and `/FontFile*` entries; PyMuPDF font details when available.
- Transparency: `/ExtGState` alpha entries.
- Vector/image: PyMuPDF drawings and image XObjects when available; `/Subtype /Image` fallback.
- Line width: PyMuPDF drawing widths when available.
- Render: PyMuPDF page pixmap when required and available.

## EPS

- Format: `%!PS-Adobe` header.
- Page size: `%%BoundingBox` points divided by 72.
- Color: PostScript device color operators.
- Encoding/compression: ASCII85/binary/ascii markers.
- Fonts: `%%DocumentSuppliedResources` and font operators.
- Line width: `setlinewidth`/`w` operators.
- Transparency: EPS has no native alpha; requested transparency must be flattened and recorded.
- Render: Ghostscript only when actually installed and run.

## Derivation, editability, and hashes

- Declared `data_file` is resolved relative to the requirements JSON and copied byte-for-byte; SHA-256 is calculated from file contents, not from a filename or requirement value.
- `figure.derived_statistics` is written exactly as computed by the supplied plotting script. The exporter does not substitute its own scientific analysis.
- The editable SVG and requested TIFF/PDF/EPS are saved from the same Figure. SVG uses `svg.fonttype=none`, retaining text elements; XML text/vector counts establish structure, not scientific correctness.
- `result.json.artifacts` records each current output path, byte count, and SHA-256 after generation. `inputs` rechecks original hashes; `lineage.chain` orders raw data, figure generation, optional statistics, editable source, requested export, and preflight.
- `result.json` is excluded from its own artifact list to avoid recursive self-hashing. A hash proves byte identity, not scientific validity.
- A changed input must be rerun through the script; a pre-generated figure with an unrelated input is invalid even if its format passes.

## Truthfulness

- A requirement value is never a measurement.
- `measured: null` means the probe was unavailable or inconclusive.
- `pass: false` is required when a required metric cannot be verified.
- Tool versions and renderer names come from the actual runtime.
- A successful structural parse does not certify scientific meaning or visual quality; the Agent must still inspect the rendered image when possible.
