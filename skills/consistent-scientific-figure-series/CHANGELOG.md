# Changelog

## v4.0.0 candidate — 2026-12-10

- Status: local fourth-submission candidate only; no platform submission, dry-run, git operation, deployed-tag claim, or v4 score.
- Baseline: copied in full from the v1 champion `outputs/submission/`, attempt `152500`, **64.75/100**, release commit `0879f77b362ee41437740626076ac3015f8f3cb2`, tag `figure-series-v1.0.0`.
- Single variable: style tokens move from declaration to binding. `scripts/style_bind.py` binds `typography.label_size`, `strokes.default_width`, `strokes.arrow_width`, each object's palette `stroke`/`text_color`, and the edge colour to the annotated SVG elements, and can repair drift idempotently.
- Binding scope is only the annotated semantic subset: node-group label text (`font-size`, `fill`), each node's first (main) graphic (`stroke`, `stroke-width`), and edge/arrow (`stroke`, `stroke-width`, marker path `fill`). `none`/`url(#...)` paints are exemptions, text outside node groups is advisory only, and icon sub-elements inside node groups are not restyled.
- `--apply` edits only `fill`, `stroke`, `stroke-width`, `font-size`, `font-family`, `font-weight`, `stroke-dasharray` at the byte level; it never adds or removes elements and never changes ids, `data-*`, text, or geometry, and refuses inline `display`/`visibility` with exit 2.
- `schemas/style.schema.json`: optional `strokes.color` palette key (default `accent`); `required` is unchanged, so existing case style files stay valid. `validate_config.py` rejects an unknown `strokes.color` key.
- `scripts/qa.py` calls the binding check inside `inspect_svg` and records blockers as `style_bind:<figure>:<element>:<binding>` in the existing check list; advisories and exemptions go to the new `style_bind` report field. `SKILL.md` adds the fixed `--apply` then `--check` step after SVG construction and forbids hand-editing `qa.json`.
- Not changed: no DPI or physical-resolution concept, no new required property, no new completion gate.
- Verification: reran all 100 v1 positive checks (now 118 with 18 binding targets) and every original fault-injection/guard case; added eight binding cases. See `SUBMISSION.md` and `work/v4-test-results/summary.json`.

## v1.0.0 champion — 2026-12-09

- Initial research-driven baseline: protected scientific content, reusable asset/object/figure mapping, explicit style tokens, mandatory per-changed-figure image-model use, editable SVG plus PNG, provenance, and dynamic result-contract QA.
- Release commit `0879f77b362ee41437740626076ac3015f8f3cb2`; tag `figure-series-v1.0.0`.
- Local synthetic verification: 3 figures, 100 positive checks, seven artifact/config/contract fault injections plus the synthetic-run guard; zero image-model calls.
- Platform attempt `152500`: **64.75/100**, `scored / partial`, `trace_factor=1`; current champion and rollback baseline. Harbor supplied no per-dimension breakdown.
