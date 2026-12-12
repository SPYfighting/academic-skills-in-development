---
name: evidence-first-chart-parser
description: "Parse scientific chart images and accompanying tables into evidence-bound structured results. Use when a task asks to read axes, units, legends, curves, bars, error bars, significance marks, scale bars, panels, or tables from a research figure and return reproducible values with source locations."
---

# Evidence-first scientific chart parser

## Purpose

Use this Skill when the user supplies one or more research chart images and asks for values, trends, comparisons, table extraction, or an evidence-backed explanation. The Agent reads the actual materials; deterministic scripts perform calibration and extraction. Never invent missing pixels, ticks, units, legends, table cells, or scientific conclusions.

## Inputs

Read all of the following when present:

- `/input/case.json` — case id and authoritative `output_contract`.
- `/input/task.md` — the case-specific task and constraints.
- Actual chart images and all accompanying tables under `/input`.
- `environment/resources.yaml` — preinstalled tools and pinned runtime paths.

Do not assume a schema from the challenge title. Discover the real files first.

## Workflow

1. Run discovery:

   ```bash
   python3 -B /skills/weekly-skill/scripts/run.py \
     --input /input --output /app/output --work /app/work
   ```

   With no plan this writes `case_profile.json`, a `chart_plan.template.json`, and an honest partial `result.json`. It does not invent chart values.

2. Inspect the real image and task. For each chart, record:
   - chart id, panel, source path, kind (`xy`, `bar`, `microscopy`);
   - x/y axis labels, units, scale (`linear` or `log`), precision;
   - at least two calibration points per axis, with pixel positions and data values;
   - series name, color, ROI, sampling step and color tolerance;
   - bar baseline/error-bar pixels or scale-bar/measurement values when relevant;
   - page, figure, panel and caption evidence;
   - uncertainties and any `contract_values` needed by the real `output_contract`.

3. Write `/app/work/chart_plan.json` using `references/plan-schema.md`. Calibration pixels must come from the actual image. If a tick, unit or legend cannot be determined, leave it unresolved and explain why.

4. Run the deterministic workflow again:

   ```bash
   python3 -B /skills/weekly-skill/scripts/run.py \
     --input /input --output /app/output --work /app/work \
     --plan /app/work/chart_plan.json
   ```

5. Review the generated overlays, CSV/JSON, QA and `result.json`. Correct the plan only when the real materials justify it. Do not edit extracted values by hand to match an expected answer.

## Output

The script writes under `/app/output`:

- `result.json` with `case_id`, all real `output_contract` fields, status, sources, uncertainties, change records and QA.
- `charts.json`, `charts.csv`, `tables.json`, per-table CSV, `evidence.json`, `qa.json`.
- `overlays/*_overlay.svg` and `overlays/*_overlay.png` for visual verification.
- Copied source images under `artifacts/` so overlays remain reviewable.

A successful result requires parsed charts or tables, evidence entries, resolved required contract fields and passing QA. Otherwise the result is `partial`; missing materials are never filled with zero.

## Chart rules

- Linear and log axes are calibrated independently. Log values must be positive.
- Use ROI to exclude legends, axes, grid lines and non-data marks from trace extraction.
- Color trace values are estimates from pixels, not exact instrument readings. Keep pixel coordinates and error estimates.
- Error bars are data only when their meaning is known. If SD/SEM/CI is not stated, describe the mark without inventing a statistical claim.
- Error-bar endpoints, color and line segment must be verified in the image; otherwise report `unverified` and no deterministic error value.
- For microscopy, convert pixel lengths only through a declared scale bar verified in the image, and verify the measurement target; otherwise report `unverified` and no real length.
- Chart evidence page/figure/panel must resolve to the task, caption or input index; invalid evidence forces partial.
- Significance markers, labels and captions are annotations, not data points.
- For microscopy, convert pixel lengths only through a declared scale bar.
- If image and table conflict, preserve both and mark the conflict; do not silently choose one.
- Sources must resolve inside `/input` to regular non-symlink files; table ids must be safe names.
- Declare and parse every discovered table. Duplicate chart ids receive stable panel-qualified keys and force partial.
- Ambiguous same-color columns and `not_detected` bars force partial; candidate segments and reasons are retained.
- Calibration pixels outside the real image are rejected.

## Failure handling

- No plan: partial result with a template plan.
- Missing source, unsupported image, missing calibration, missing unit, no detected pixels, ambiguous overlaps or failed QA: record the error and uncertainty, keep real partial artifacts, and identify what a human must check.
- Never claim an official score. Local synthetic self-tests only validate implementation behavior.

## References

- `references/plan-schema.md`
- `references/output-schema.md`
- `references/qa-checklist.md`
- `examples/` — explicitly synthetic minimal example, not a formal test case.
