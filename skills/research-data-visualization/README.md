# research-data-visualization

A deterministic, auditable research-visualization Skill for unknown tabular case schemas.

## Quick start

```bash
python scripts/run.py all --input /input --work /app/work --output /app/output
```

Optional: write `/app/work/plan.json` using `references/plan-schema.md`, then rerun `all`. `discover` and `contract` are diagnostic only.

## What it produces

- Editable SVG, vector PDF, 300 dpi PNG.
- Per-chart data CSV and statistics JSON.
- Exact-size single or multi-panel figure, per-panel artifacts, figure contract, captions, raw snapshot, source hashes, cleaning/change log, accessibility audit, rendered visual-QA page, and task/output contract coverage.
- Recomputed QA, environment, actual code, and contract-aware `result.json`.

## Supported inputs

CSV/TSV/TXT, JSON/JSONL, Excel sheets, and read-only SQLite tables. Long and wide tables are supported. The runner reads at most 200,000 rows per table and records truncation.

## Dependencies

Required: Python 3.10+, pandas, numpy, matplotlib. Optional but recommended: SciPy (tests/CI), Pillow (PNG inspection), fonttools, openpyxl (Excel), and Poppler (`pdftoppm`/`pdfinfo`/`pdffonts`). Without `pdftoppm`, the visual-review page falls back to the final PNG and records `png-copy-300dpi`. No seaborn dependency.

## Boundaries

Does not invent data, units, significance, software state, or benchmark scores. Does not beautify images or draw decorative schematics. Does not replace study design or statistical-method review.

## Validation

The v1/v2 baselines were exercised on a synthetic Chinese long-table case, UCI Iris CSV, UCI Wine SQLite, and a wide time-series case. v3 adds figure contracts, anti-redundancy, exact 89/183 mm exports, multi-panel composition, raw snapshots, palette contrast screening, and rendered PDF visual QA. v5 is a final stabilization-only candidate: it supplies the same documented visual-QA JSON and page PNG for single-panel figures and makes their presence a required check, without changing selection, statistics, cleaning, planning, or existing chart pixels. The isolated 13-case regression passed, including malformed-plan and no-data degradation; single-panel PDF rendering and PNG-copy fallback both passed 25/25 checks. Key single-panel, Chinese, Iris, Wine, and dual-panel renders were visually inspected. These are local checks, not hidden Harbor scores.

## Provenance

See `NOTICE.md` and the repository root `LICENSE`.
