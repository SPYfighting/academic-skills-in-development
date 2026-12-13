# Synthetic example (not an official case)

`make_examples.py` creates `source_deck.pptx`, `target_template.pptx`, `synthetic_figure.png`, and `case.json` in a runtime work directory. The six-slide source has a cover, long title, numeric/unit text, figure and caption, limitations, final slide, per-slide sources, uncertainty statements, distinct speaker notes, and a real editable column chart with an embedded workbook on slide 5. Adaptation verifies chart XML and direct relationship/workbook bytes after save/reopen; an unsafe copy must be `partial`, not a raster substitute. All scientific-looking content is explicitly synthetic.

The binary files are generated locally and are **not** included in the text-only submission package.

```bash
python3 "$SKILL_DIR/examples/make_examples.py" /tmp/layout-example/input
python3 "$SKILL_DIR/scripts/discover_case.py" --case /tmp/layout-example/input/case.json --input-dir /tmp/layout-example/input --work-dir /tmp/layout-example/work
python3 "$SKILL_DIR/scripts/map_deck.py" --source /tmp/layout-example/input/source_deck.pptx --template /tmp/layout-example/input/target_template.pptx --case /tmp/layout-example/input/case.json --work-dir /tmp/layout-example/work
python3 "$SKILL_DIR/scripts/adapt_deck.py" --source /tmp/layout-example/input/source_deck.pptx --template /tmp/layout-example/input/target_template.pptx --map /tmp/layout-example/work/adaptation_map.json --work-dir /tmp/layout-example/work --output-dir /tmp/layout-example/output
python3 "$SKILL_DIR/scripts/render_deck.py" --pptx /tmp/layout-example/output/presentation.pptx --output-dir /tmp/layout-example/output --expected-pages 6
python3 "$SKILL_DIR/scripts/build_result.py" --case /tmp/layout-example/input/case.json --output-dir /tmp/layout-example/output --field 'custom_required_field="synthetic example only"'
```

A missing renderer or unresolved required field produces `partial`; a missing/corrupt editable deck or failed content/inheritance check produces `failed`. The example has no official score, comparison, or scientific conclusion.
