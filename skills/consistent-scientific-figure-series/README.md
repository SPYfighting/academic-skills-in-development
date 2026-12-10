# Consistent Scientific Figure Series

A loadable text Skill for a Harness Agent that must **actually call an environment image-generation/edit model**, reuse approved scientific assets, and deliver a coherent editable figure series. It is designed for restyling, replacing, and adding figures without changing protected science.

## What it does

- Discovers `/input/case.json`, `/input/task.md`, source files, and the case's actual `output_contract`.
- Freezes an asset → object → figure/node mapping plus scientific statements, exact text, orientation, node counts, and directed edges.
- Stores palette, typography, strokes, layout, object geometry/icon and render variants as explicit reusable tokens.
- Requires one inspected model draft per changed figure. For an existing annotated editable SVG, the draft is visual reference only: the source SVG supplies all semantics and geometry, and only allowlisted presentation styles change. Add/replace without an editable SVG retain their v1 authoritative-source reconstruction.
- Validates mapping/style schemas, SVG semantics, protected text, node/edge counts and direction, source-vs-final preservation, PNG structure, generation records, required files, and mandatory `result.json` fields.
- Makes `replace`/`add` inherit an existing figure and style version rather than starting a new visual language.

## Entrypoint and runtime

Read `SKILL.md`. The normal mount is `/skills/weekly-skill`; runtime inputs are `/input`, scratch is `/app/work`, and results are `/app/output`. The scripts require Python 3 and no third-party packages. PNG rendering itself uses an environment-provided renderer; model generation uses the actual Harness image tool, not these scripts.

Canonical runtime outputs:

```text
/app/output/result.json
/app/output/asset_map.json
/app/output/style.json
/app/output/generation_runs.json
/app/output/qa.json
/app/output/figures/<figure-id>.svg
/app/output/figures/<figure-id>.png
```

The case `output_contract` may require different or additional paths/fields; those exact requirements win.

## Local synthetic verification

Run from this directory, with scratch **outside** the package:

```bash
python3 scripts/selftest.py --work /app/work/consistent-series-selftest
```

The test uses three hand-written SVG fixtures (`restyle`, `replace`, `add`) and creates temporary structurally valid PNGs. It runs discovery, schema/reference validation, result assembly, the unchanged v1 100 positive QA checks, all eight original fault-injection/guard cases, and the text-package contract check. The v3 source-preservation suite additionally proves that a real style edit leaves text, nodes, edges, XML IDs, geometry and non-style attributes unchanged, remains compatible with all 100 v1 checks, and rejects six mutations: text, node identity, edge direction, XML ID, geometry, and `display:none` semantic hiding. It makes **zero model calls** and is not a visual-quality benchmark. See `SUBMISSION.md` and `CHANGELOG.md` for the recorded run.

Package-only check:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/package_qa.py --root . --report /app/work/package-qa.json
```

Individual commands:

```bash
python3 scripts/discover_case.py --input /input --work /app/work
python3 scripts/validate_config.py --mapping /app/work/asset_map.json --style /app/work/style.json --input /input
python3 scripts/source_svg_style.py --source '/input/<figure-source.svg>' --output '/app/output/figures/<figure-id>.svg' --mapping /app/work/asset_map.json --style /app/work/style.json --figure-id '<figure-id>' --report '/app/work/source-preservation/<figure-id>.json'
python3 scripts/build_result.py --case /input/case.json --mapping /app/output/asset_map.json --runs /app/output/generation_runs.json --result /app/output/result.json --status partial
python3 scripts/qa.py --case /input/case.json --mapping /app/output/asset_map.json --style /app/output/style.json --runs /app/output/generation_runs.json --result /app/output/result.json --output /app/output --report /app/output/qa.json
```

## v3 candidate scope and baseline

v1 attempt `152500` scored **64.75/100** and remains the champion. v2 attempt `153161` scored **64.0/100**, a **−0.75** regression, so its checkpoint/finalization approach is archived and none of its code is included. v3 was copied from the v1 package and changes only the editable-SVG construction strategy: source-preserving style editing instead of model-guided redraw. The generic Harbor summaries have no per-dimension breakdown, so no score gain is assumed. The required v3 tag URL is a candidate locator, not evidence that the tag has been deployed.

## Boundaries

- No invented scientific content, data, credentials, model calls, checks, or scores.
- The model draft does not override the source content map or an editable source SVG; visual/scientific review remains an Agent responsibility.
- The strict source editor supports annotated editable SVG without DTD/entity dependencies. It does not infer missing semantic IDs/layers or normalize a plain/raster source into a new drawing; incompatible inputs remain partial rather than receiving a hidden redraw.
- Automated QA requires semantic `data-*` annotations. It does not perform pixel similarity, OCR, full CSS computation, font rendering checks, or scientific reasoning.
- Only the small JSON Schema subset used by the bundled schemas is implemented internally.
- The submission intentionally contains no PNG, formal hidden-case answer, generated `result.json`, binary, or credential. Runtime PNGs and `result.json` are produced by the Harness Agent.
