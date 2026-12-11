# Changelog

## v5.0.0 candidate — 2026-12-11

- Status: local fifth-submission candidate only; no platform submission, dry-run, git operation, deployed-tag claim, or v5 score.
- Baseline: copied in full from the v4 champion `outputs/v4/submission` (platform **70.5/100**, the only significant gain over v1's 64.75). v5 keeps every v4 mechanism and changes one variable.
- Single variable: extend the existing binding/self-healing scope of `scripts/style_bind.py`; no new completion gate, no new required field, no new required artifact.
  - Title text `font-size` binds to `typography.title_size` and annotation text `font-size` to `typography.annotation_size`. The role comes from the labelled semantic marker (`data-text-role="title"`/`"annotation"`, or `id="title"`/`"annotation"`), never from guessing a font size; untagged outside text stays advisory.
  - Every measured top-level unit (root `<g>`, root shape, role-tagged root text; background excluded) must keep at least `layout.margin` to the canvas edge. The box is computed from element geometry plus an estimated text box (0.8 em ascent, 0.2 em descent, 0.6 em per character, `text-anchor` aware); paths use a conservative control-point box. `--apply` repairs by translating the whole unit with `transform="translate(dx, dy)"`, recording before/after gaps; relative positions inside the unit are unchanged.
  - The root background rect's `fill` binds to the colour resolved from `layout.background`: palette key first, then `#RRGGBB`, then a small CSS-name map (`white` → `#FFFFFF`). `schemas/style.schema.json` keeps `layout.background` a free string and relaxes `layout.margin`/`layout.background` from required to optional, so existing 1.0 case style files stay valid.
- Safety boundary unchanged: only whitelisted presentation attributes (`fill`, `stroke`, `stroke-width`, `font-size`, `font-family`, `font-weight`, `stroke-dasharray`, plus the layout-repair `transform`) are written; `--apply` adds/removes no element and changes no id, `data-*`, text content, font family, or shape geometry. A missing or unresolvable `layout.margin` / `layout.background`, an unmeasurable unit, or a non-translate transform is skipped and recorded as an exemption — no error, no failure, no guessed default.
- Examples: fixtures gained an explicit `data-role="background"`, a role-tagged title/annotation, and stayed margin-compliant (title baseline moved, fig-c content shifted up 2 px). Text content is unchanged.
- Verification: `selftest.py` now runs 22 tests and 130 positive checks (30 binding targets, 12 new: 3 title, 3 annotation, 3 background, 3 margin). Added: 3-injection title/annotation/background repair (3 blockers → 3 changes → exact byte restore), margin violation detection and whole-unit translation (1 blocker → `translate(32, 0)` → gap 32, relative coordinates stable), second-apply idempotency with identical SHA-256, three layout-token exemption cases with `qa.ok` true, and a `<text>` content invariance assertion across two apply passes. All previous checks and fault injections remain.
- Not changed: no DPI or physical-resolution concept, no new required property, no model call, no aesthetic claim.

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
