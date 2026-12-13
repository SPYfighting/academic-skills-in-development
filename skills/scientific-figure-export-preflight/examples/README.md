# Data-derived synthetic example

`raw_data.csv` contains 24 hand-written **synthetic representative implementation values**: two conditions, four times, three replicates. They are not experimental observations, official case data, or scientific evidence.

`plotting_example.py` reads that exact sibling CSV, groups by condition/time, calculates arithmetic mean, sample SD (`ddof=1`) and SEM (`sample SD / sqrt(n)`), then maps all 24 raw points and eight mean ± SEM positions. It exposes the computed rows as `figure.derived_statistics` for persistence by the exporter.

`requirements.example.json` declares the raw input, data mapping, statistic, editable SVG and derived-statistics filenames. At runtime the fixed entry point copies the input bytes to `source_data.csv`, generates `example.source.svg` and the requested export from the same Figure, and writes real hashes into `run_manifest.json` and `result.json`.

```bash
python3 export_artwork.py examples/requirements.example.json examples/plotting_example.py /tmp/artwork-example
python3 scripts/build_result.py --case examples/requirements.example.json \
  --output-dir /tmp/artwork-example \
  --field 'custom_required_field={"value":"representative-data-derived"}'
```

No expected TIFF/PDF/EPS/PNG, preflight, or result is stored in this text-only Skill package. Never use this fixture to replace a case's actual plotting input.
