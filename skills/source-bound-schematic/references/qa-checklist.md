# QA checklist

## Before rendering

- [ ] `case_profile.json` exists and lists the actual source files.
- [ ] `task.md` has been read; its requirements override assumptions.
- [ ] Every entity, relation, and data panel has at least one evidence ID.
- [ ] Every evidence ID resolves to a source, locator, and quote/value.
- [ ] No value, unit, gene name, time point, or concentration was added without a source.
- [ ] Existing editable source is used in `mode: "edit"` when the task asks for an edit.

## After rendering

Open `qa.json`; every `ok: false` needs a fix or an explicit uncertainty.

- [ ] SVG parses and contains `<text>` elements (not outlined text).
- [ ] No `<image>` is used for the main figure content.
- [ ] All entity and relation IDs are present.
- [ ] No node overlaps another node.
- [ ] No label overflows its node.
- [ ] Legend covers every entity type and relation type used.
- [ ] Arrow markers are defined and point in the intended direction.
- [ ] PDF exists, is non-empty, and has extractable text.
- [ ] PNG exists, is at least 800×600, and is not blank.

## Visual inspection of `figure.png`

- [ ] Arrows start and end at the correct entities; inhibition uses a T-bar.
- [ ] Upstream/downstream order matches the source.
- [ ] Containment is drawn as an enclosure, not a parallel node.
- [ ] Every label is legible at print size; no text is clipped or hidden.
- [ ] Panel labels, subfigure numbering, axis labels, and units are present.
- [ ] Chart values and category counts match the source table.
- [ ] Colors are consistent between the figure and the legend.

## Result

- [ ] `result.json` has `case_id` and every `output_contract` field.
- [ ] `status` is `success` only when all checks pass and no material uncertainty remains.
- [ ] `partial` lists exactly what is missing or uncertain.
- [ ] `changes.json` records every source-preserving edit.
- [ ] `run.log` records the renderer actually used.

## Common fixes

| Symptom | Fix |
|-|-|
| Panels overlap | Reduce per-panel content or let the canvas expand; do not manually overlap |
| Inhibition looks like activation | Set `type: "inhibition"`; the renderer draws a T-bar |
| A label is hidden | Shorten the label, increase node width via a longer wrapped label, or move the edge label |
| Chart values do not match the table | Re-read the table; check row/column order and units |
| Legend has an extra category | Remove the unused entity type or add the missing entity |
| PDF text is not extractable | Try another renderer; check `pdffonts`; do not deliver an outlined-only PDF |
| Source edit did not match | Inspect `changes.json`; use the exact text or element id from the source |
