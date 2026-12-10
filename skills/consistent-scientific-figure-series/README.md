# Consistent Scientific Figure Series

A loadable text Skill for a Harness Agent that must **actually call an environment image-generation/edit model**, reuse approved scientific assets, and deliver a coherent editable figure series. It is designed for restyling, replacing, and adding figures without changing protected science.

## What it does

- Discovers `/input/case.json`, `/input/task.md`, source files, and the case's actual `output_contract`.
- Freezes an asset → object → figure/node mapping plus scientific statements, exact text, orientation, node counts, and directed edges.
- Stores palette, typography, strokes, layout, object geometry/icon and render variants as explicit reusable tokens.
- Requires one inspected model draft per changed figure, then editable SVG reconstruction and SVG-derived PNG export.
- **v2 single change:** atomically checkpoints each completed figure's SVG/PNG, configs, invocation log, result, and QA before the next model call. Final success is bound to complete artifacts, explicit real-call records, visual review, and QA; partial snapshots never masquerade as complete.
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

The test uses three hand-written SVG fixtures (`restyle`, `replace`, `add`) and creates temporary structurally valid PNGs. It runs discovery, schema/reference validation, result assembly, 100 positive QA checks, the original seven negative fault-injection cases, the original synthetic-run guard, three incremental checkpoint states, and new guards against synthetic finalization, missing-PNG finalization, and records lacking `model_call: true`. The final package check is asserted rather than merely reported. It makes **zero model calls** and is not a visual-quality benchmark. See `SUBMISSION.md` and `CHANGELOG.md` for the actual recorded run.

Package-only check:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/package_qa.py --root . --report /app/work/package-qa.json
```

Individual commands:

```bash
python3 scripts/discover_case.py --input /input --work /app/work
python3 scripts/validate_config.py --mapping /app/work/asset_map.json --style /app/work/style.json --input /input
python3 scripts/checkpoint.py --case /input/case.json --mapping /app/work/asset_map.json --style /app/work/style.json --runs /app/work/generation_runs.json --output /app/output
# Only after actual final-PNG review and complete real generation:
python3 scripts/checkpoint.py --case /input/case.json --mapping /app/work/asset_map.json --style /app/work/style.json --runs /app/work/generation_runs.json --output /app/output --visual-review-passed --request-success
```

## v2 candidate scope and baseline

v1 attempt `152500` scored **64.75/100** (`scored / partial`, `trace_factor=1`); its generic summary contained no per-dimension breakdown. The v1 release was commit `0879f77b362ee41437740626076ac3015f8f3cb2`, tag `figure-series-v1.0.0`. v2 therefore changes only checkpoint/finalization scheduling and provenance binding, not the style system, asset mapping, SVG semantics, or contract checker. No v2 platform score or real-model quality result is claimed, and the v2 tag link is a required candidate locator rather than evidence of deployment.

## Boundaries

- No invented scientific content, data, credentials, model calls, checks, or scores.
- The model draft does not override the source content map; visual/scientific review remains an Agent responsibility.
- Automated QA requires semantic `data-*` annotations. It does not perform pixel similarity, OCR, full CSS computation, font rendering checks, or scientific reasoning.
- Only the small JSON Schema subset used by the bundled schemas is implemented internally.
- The submission intentionally contains no PNG, formal hidden-case answer, generated `result.json`, binary, or credential. Runtime PNGs and `result.json` are produced by the Harness Agent.
