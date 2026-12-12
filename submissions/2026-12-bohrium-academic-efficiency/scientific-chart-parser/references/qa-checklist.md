# QA checklist

Before accepting a chart parsing result:

- [ ] Real `case.json`, `task.md`, materials and `output_contract` were discovered.
- [ ] Every chart/table source resolves inside `/input` to a regular non-symlink file.
- [ ] Chart ids are unique or have stable panel-qualified conflict keys.
- [ ] Table ids are safe names and cannot traverse the output directory.
- [ ] Every discovered table is declared and parsed.
- [ ] Calibration pixels lie inside the actual image.
- [ ] Ambiguous same-color columns record candidate segments and force `partial`.
- [ ] `not_detected` bars fail QA and force `partial`.
- [ ] `case_id` comes from case.json/profile; a mismatching plan is partial.
- [ ] `fields` / `required_fields` / `result_fields` wrappers are expanded without placeholder fields.
- [ ] Malformed JSON/UTF-8 plans still write a partial result with discovered materials and real tables.
- [ ] Chart evidence page/figure/panel resolves to the task, caption or input index; mismatches force partial.
- [ ] `required_result_fields` is expanded without a wrapper placeholder.
- [ ] Duplicate table ids have stable unique keys and separate CSV exports.
- [ ] Non-object chart/table entries are indexed errors while valid entries continue and a partial result is written.
- [ ] Error-bar endpoints, color and line segment are verified in the image; otherwise no deterministic error value is reported.
- [ ] Microscopy scale-bar position/length and measurement target are verified; otherwise no real length is reported.
- [ ] Every chart source exists and its hash is recorded.
- [ ] Axis scale, label, unit and calibration points come from the actual image.
- [ ] Linear/log calibration residuals were reviewed.
- [ ] ROI excludes legend, axes, grid and annotation marks unless they are the task target.
- [ ] Series names and colors match the legend.
- [ ] Extracted values retain pixel coordinates, units and error estimates.
- [ ] Error bars are not assigned SD/SEM/CI meaning without evidence.
- [ ] Significance marks are not treated as data points.
- [ ] Scale-bar conversions declare pixel length, real length and unit.
- [ ] All supplied tables were parsed with source and units.
- [ ] Image/table conflicts are preserved and marked.
- [ ] Missing pixels, ticks, legends, units or data are not invented or filled with zero.
- [ ] `result.json` contains `case_id` and every real `output_contract` field.
- [ ] Overlays open and show the declared ROI, calibration and extracted points/bars.
- [ ] QA passed for `success`; otherwise status is `partial` with reasons.
