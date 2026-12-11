# Consistent Scientific Figure Series

A loadable text Skill for a Harness Agent that must **actually call an environment image-generation/edit model**, reuse approved scientific assets, and deliver a coherent editable figure series. It is designed for restyling, replacing, and adding figures without changing protected science.

## What it does

- Discovers `/input/case.json`, `/input/task.md`, source files, and the case's actual `output_contract`.
- Freezes an asset → object → figure/node mapping plus scientific statements, exact text, orientation, node counts, and directed edges.
- Stores palette, typography, strokes, layout, object geometry/icon and render variants as explicit reusable tokens.
- Requires one inspected model draft per changed figure, then editable SVG reconstruction and SVG-derived PNG export.
- Binds the declared tokens to the finished SVGs (`scripts/style_bind.py --apply` then `--check`) so node label size/colour, main-shape stroke, edge/arrow colour and width, title/annotation sizes, the root background fill, and the minimum content-to-canvas margin are enforced rather than merely declared.
- Validates mapping/style schemas, SVG semantics, protected text, node/edge counts and direction, PNG structure, generation records, required files, and mandatory `result.json` fields.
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

The test uses three hand-written SVG fixtures (`restyle`, `replace`, `add`) and creates temporary structurally valid PNGs. It runs discovery, schema/reference validation, result assembly, 130 positive QA checks (30 of them style-binding targets, 12 of those new in v5), the seven original negative fault-injection cases, twelve style-binding cases (zero false positives, three-deviation repair, idempotent re-apply, advisory-only outside text, paint exemption, unsafe inline-style refusal, unknown `strokes.color`, optional `strokes.color` compatibility, title/annotation/background repair, margin translation with stable relative coordinates, `layout.margin`/`layout.background` exemptions, unchanged `<text>` content), a guard proving synthetic runs fail without the explicit local-only flag, and the text-package contract check. It makes **zero model calls** and is not a visual-quality benchmark. See `SUBMISSION.md` for the actual recorded run.

Package-only check:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/package_qa.py --root . --report /app/work/package-qa.json
```

Individual commands:

```bash
python3 scripts/discover_case.py --input /input --work /app/work
python3 scripts/validate_config.py --mapping /app/work/asset_map.json --style /app/work/style.json --input /input
python3 scripts/build_result.py --case /input/case.json --mapping /app/output/asset_map.json --runs /app/output/generation_runs.json --result /app/output/result.json --status partial
python3 scripts/qa.py --case /input/case.json --mapping /app/output/asset_map.json --style /app/output/style.json --runs /app/output/generation_runs.json --result /app/output/result.json --output /app/output --report /app/output/qa.json
python3 scripts/style_bind.py --apply --style /app/output/style.json --mapping /app/output/asset_map.json --output /app/output
python3 scripts/style_bind.py --check --style /app/output/style.json --mapping /app/output/asset_map.json --output /app/output
```

## Boundaries

- No invented scientific content, data, credentials, model calls, checks, or scores.
- The model draft does not override the source content map; visual/scientific review remains an Agent responsibility.
- Automated QA requires semantic `data-*` annotations. It does not perform pixel similarity, OCR, full CSS computation, font rendering checks, or scientific reasoning.
- Only the small JSON Schema subset used by the bundled schemas is implemented internally.
- The submission intentionally contains no PNG, formal hidden-case answer, generated `result.json`, binary, or credential. Runtime PNGs and `result.json` are produced by the Harness Agent.
