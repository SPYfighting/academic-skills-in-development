# research-data-visualization

A deterministic, auditable research-visualization Skill for unknown tabular case schemas.

## Quick start

```bash
python scripts/run.py discover --input /input --work /app/work
python scripts/run.py contract --input /input --work /app/work
python scripts/run.py all --input /input --work /app/work --output /app/output
```

Optional: write `/app/work/plan.json` using `references/plan-schema.md`, then rerun `all`.

## What it produces

- Editable SVG, vector PDF, 300 dpi PNG.
- Per-chart data CSV and statistics JSON.
- Captions, source hashes, cleaning/change log, selection rationale, task/output contract coverage.
- Recomputed QA, environment, actual code, and contract-aware `result.json`.

## Supported inputs

CSV/TSV/TXT, JSON/JSONL, Excel sheets, and read-only SQLite tables. Long and wide tables are supported. The runner reads at most 200,000 rows per table and records truncation.

## Dependencies

Required: Python 3.10+, pandas, numpy, matplotlib. Optional but recommended: SciPy (tests/CI), Pillow (PNG inspection), fonttools, openpyxl (Excel). No seaborn dependency.

## Boundaries

Does not invent data, units, significance, software state, or benchmark scores. Does not beautify images or draw decorative schematics. Does not replace study design or statistical-method review.

## Validation

The v1 baseline was exercised on a synthetic Chinese long-table case, UCI Iris CSV, UCI Wine SQLite, and a wide time-series case. The v2 contract compiler additionally checks explicit units, SEM/SD/CI, significance, panel labels, and JSON-schema output fields. Local QA covered data recomputation, source hashes, live SVG text, PDF font embedding, PNG DPI, captions, and output-contract fields. These are local checks, not hidden Harbor scores.

## Provenance

See `NOTICE.md` and the repository root `LICENSE`.
