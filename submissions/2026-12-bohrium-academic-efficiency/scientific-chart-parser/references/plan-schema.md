# chart_plan.json schema

The Agent creates this file from the actual case. All paths are relative to `/input`.

```json
{
  "case_id": "copy-from-case.json",
  "summary": "Short evidence-bound summary",
  "charts": [
    {
      "id": "figure1-panel-a",
      "source": "figures/figure1.png",
      "kind": "xy",
      "panel": "A",
      "x_axis": {
        "label": "Time",
        "unit": "s",
        "scale": "linear",
        "precision": 3,
        "points": [
          {"pixel": 80, "value": 0},
          {"pixel": 280, "value": 10}
        ]
      },
      "y_axis": {
        "label": "Signal",
        "unit": "mV",
        "scale": "linear",
        "precision": 3,
        "points": [
          {"pixel": 300, "value": 0},
          {"pixel": 100, "value": 100}
        ]
      },
      "series": [
        {
          "name": "control",
          "color": "#0000ff",
          "roi": [70, 80, 290, 310],
          "sample_step": 2,
          "tolerance": 100
        }
      ],
      "evidence": {
        "page": 1,
        "figure": "Figure 1",
        "panel": "A",
        "caption": "Source caption or location"
      }
    }
  ],
  "tables": [
    {"id": "table1", "source": "tables/table1.csv", "role": "raw_table", "units": {"time": "s"}}
  ],
  "contract_values": {},
  "uncertainties": []
}
```

## Axis calibration

- `points` need at least two distinct pixel positions.
- For x axes, `pixel` may be a scalar x coordinate or `[x, y]`; for y axes it may be a scalar y coordinate or `[x, y]`.
- `scale` is `linear` or `log`. Log values must be positive.
- The script fits all supplied points and records residuals. Large residuals require plan review.
- Every calibration pixel must lie inside the actual source image. Out-of-image points are rejected and force `partial`.

## Paths, ids and table coverage

- `source` must be a relative path resolving to a regular, non-symlink file inside `/input`; absolute paths and traversal are rejected.
- Chart ids should be unique. Duplicate ids receive stable panel-qualified keys and force `partial`.
- Table ids may contain only letters, digits, `.`, `_` and `-`, may not contain `..`, and may not be absolute or contain path separators.
- Every table file discovered in the input must be declared in `tables` and parsed successfully; omissions force `partial`.
- Duplicate table ids receive stable `__2`, `__3` suffixes and force `partial`; separate CSV files are written.
- Non-object chart/table entries are reported by index and skipped while valid entries continue; the result is partial.

## Chart evidence

- `evidence.page` must be a positive integer.
- `evidence.figure` must be a non-empty label. If the task/caption/input index contains figure references, the label must appear there.
- `evidence.panel` must match the chart panel when both are present.
- Invalid or unverifiable evidence writes errors/uncertainties, fails evidence QA and forces `partial`.

## Ambiguity and missing bars

- If a same-color column contains multiple candidate segments, the script records the column, candidate segments and selected segment in `charts.json` and forces `partial`.
- A bar with no detected pixels is recorded as `not_detected`, fails QA and forces `partial`; no value is invented.

## Bar charts

Use `kind: "bar"` with `bars` instead of `series`:

```json
{
  "id": "figure2",
  "source": "figures/figure2.png",
  "kind": "bar",
  "x_axis": {"label": "Group", "unit": "", "scale": "linear", "points": [{"pixel": 100, "value": 1}, {"pixel": 200, "value": 2}]},
  "y_axis": {"label": "Response", "unit": "mV", "scale": "linear", "points": [{"pixel": 250, "value": 0}, {"pixel": 50, "value": 100}]},
  "bars": [
    {"name": "A", "color": "#0000ff", "roi": [80, 40, 120, 255], "baseline_pixel": 250, "error_bar": {"top_pixel": 80, "bottom_pixel": 90, "color": "#ff0000", "tolerance": 100}}
  ],
  "evidence": {"page": 1, "figure": "Figure 2", "panel": "A"}
}
```

## Microscopy

Use `kind: "microscopy"` with a declared scale bar. v1 verifies the scale-bar line/length and the measurement target against the image; missing or mismatched verification marks the scale/measurement `unverified`, reports no real length and forces `partial`.

```json
{
  "id": "figure3",
  "source": "figures/figure3.png",
  "kind": "microscopy",
  "scale_bar": {"pixel_length": 100, "real_length": 10, "unit": "um", "position": [50, 250, 150, 250], "color": "#000000", "tolerance": 120},
  "measurements": [{"name": "cell-1", "pixel_length": 50, "verification": {"bbox": [120, 100, 220, 180], "color": "#000000", "tolerance": 120}}],
  "evidence": {"page": 1, "figure": "Figure 3", "panel": "A"}
}
```

## Contract values

If the real `output_contract` contains fields not generated automatically, add evidence-backed values under `contract_values`. Missing required fields remain `null`, are listed in `unresolved_output_contract_fields`, and force `partial`.
