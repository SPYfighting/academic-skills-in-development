# Changelog

## 1.1.0 — local v2 data-lineage branch

- Replaced hard-coded example points with a 24-row CSV read at runtime; added eight group means, sample SD, SEM, raw-point mapping, and error bars.
- Added byte-identical raw-data snapshots, plotting-supplied derived-statistics export, and same-Figure editable SVG with live text.
- Added `run_manifest.json`, real input/output byte counts and SHA-256, ordered derivation lineage, and dynamic-result integration; `result.json` excludes recursive self-hashing.
- Preserved the fixed three-argument CLI and v1 TIFF/PDF/EPS measurement/render probes and package QA.
- Added the shared `scripts/preflight.py --smoke` entry for package and lineage-helper checks.
- Planned tag `scientific-figure-export-preflight-v1.1.0`; no Git publication or platform submission is claimed.

## 1.0.0 — local v1 baseline

- Added fixed `export_artwork.py` CLI for supplied matplotlib figures.
- Added TIFF/PDF/EPS independent preflight probes.
- Added optional Pillow/PyMuPDF/Ghostscript rendering with truthful unverified states.
- Added dynamic `result.json` builder and text-package QA.
- Added synthetic plotting/requirements example.
- No official case or platform score is claimed.
