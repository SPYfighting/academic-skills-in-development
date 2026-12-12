# Evidence-first chart parser v1.0.2

A lightweight Agent Skill for turning scientific chart images and accompanying tables into evidence-bound structured results.

## Quick start

The evaluator installs this directory under `/skills/weekly-skill`.

```bash
python3 -B /skills/weekly-skill/scripts/run.py \
  --input /input --output /app/output --work /app/work
```

Inspect `case_profile.json` and the actual materials, then create `/app/work/chart_plan.json` following `references/plan-schema.md`.

```bash
python3 -B /skills/weekly-skill/scripts/run.py \
  --input /input --output /app/output --work /app/work \
  --plan /app/work/chart_plan.json
```

## Output

- `result.json` with real `output_contract` fields, status, sources, uncertainties, change records and QA.
- `charts.json`, `charts.csv`, `tables.json`, per-table CSV and `evidence.json`.
- SVG and PNG overlays under `overlays/`; copied source images under `artifacts/`.

## Supported in v1

- Linear/log XY line and scatter charts with Agent-declared calibration and series ROI.
- Bar charts with declared baseline and optional error-bar pixels.
- Microscopy scale-bar conversion.
- CSV, TSV, JSON-record and Markdown tables.

## Boundaries

- No model weights, network access or automatic package installation.
- The Agent must read the real image and declare calibration/ROI; the script does not guess ticks or units.
- Unknown image formats require an available Pillow build or conversion by the runtime tools; otherwise the result is partial.
- Local synthetic tests are not official scores or hidden-case outputs.

## Files

- `SKILL.md` — Agent entry point.
- `scripts/` — deterministic discovery, calibration, extraction, table and result tools.
- `references/` — plan, output and QA contracts.
- `examples/` — explicitly synthetic minimal example.
- `SUBMISSION.md` — task/work/effect statement.
- `GITHUB_URL.txt` — planned public tag; release steward updates after push.
