# VALIDATION v4

Local self-test only (`scripts/selftest.py --work work/v4-test-results`). No image
model was called (`model_calls=0`), no official case pack, no platform score.

## Self-test

18/18 checks pass (10 inherited + 8 new). Positive checks rise from 100 to 118
(18 binding targets across three example figures), all green: 0 blocking,
0 advisory, 0 exemption on the unmodified examples.

## Drift, repair, idempotence

Injecting three deviations — label `font-size` 15 → 13.5, primary shape
`stroke-width` 2 → 1.6, edge `stroke` accent → `#000000` — makes `--check` exit 1
with exactly three blocking findings and `qa.py` failing the same three.
`--apply` exits 0 with exactly three audited changes (before/after/line), restores
`fig-a` byte-identically to the source sample, and leaves `fig-b`/`fig-c` SHA-256
unchanged. A second `--apply` records zero changes and leaves all three SVG hashes
identical.

## Boundaries

Group-external title size 17 yields advisory only and `qa.ok` stays true.
`url(#grad)` paint is recorded as an exemption rather than a failure. Inline
`display:none` makes `--apply` exit 2 without touching the file. `strokes.color`
naming an absent palette key is rejected by `validate_config.py`; omitting the key
still validates.

## Package

37 files, 156,630 bytes, `package_qa` ok, no AppleDouble sidecars, no bytecode.

## Not verified

Real generated-figure appearance, hidden case contracts, and any rubric-level
score. The v1 directory still contains 45 AppleDouble metadata files; they must be
excluded whenever v1 itself is packaged.
