# PLAN v4 — bind style tokens instead of declaring them

Baseline: v1 (`figure-series-v1.0.0`, attempt 153163 = 64.75/100). v2 (completion
gate) and v3 (strict source-preserving style editing) both scored 64.0 and are
archived; neither is extended.

## Gap

Only about a fifth of the tokens in `style.json` are consumed by any script:
`font-family`, each mapped node's `fill`, the token attributes and the style
version. Title/label/annotation sizes, stroke widths, stroke colours, text
colours, edge colour and layout spacing are declared in the schema and described
in prose, and nothing enforces them. The example figures pass because their author
typed the right values by hand, not because the package applies them.

## Single variable

Tokens become bound and self-healing: `scripts/style_bind.py` gains `--check`
(detect drift, exit 1 on blocking findings) and `--apply` (idempotent repair,
exit 2 on unsafe input). Binding is limited to annotated elements — label text
size and colour, each node's primary shape stroke and stroke width, and edge
stroke/width including the marker path — so it cannot flatten the icon palette or
the title hierarchy the way v3 did. Group-external text produces advisory only.
`schemas/style.schema.json` gains an optional `strokes.color` (falling back to the
palette accent), because edge colour currently has no token at all.

## Deliberately excluded

No physical-resolution target: `viewBox` has no physical size, no renderer is
available locally, and a hidden case may specify its own pixel dimensions. No new
required attribute. No new completion gate.

## Honest limits

`model_calls=0` locally; no image model was invoked, so nothing here shows real
generated-figure quality. No official case pack, no platform score. The mechanism
is verifiable only as: detection fires on drift, repair removes it, repair is
idempotent, and untouched attributes stay byte-identical.

## Rollback

Any regression in the original checks, any change outside the attribute
whitelist, any non-idempotent repair, or any false blocking finding on the existing
examples blocks submission. If the platform score is ≤ 64.75, v1 stays champion.
