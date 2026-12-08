# Diagram grammar and layout

## Relation semantics

Use the visual grammar consistently; a reviewer reads the arrow before reading the caption.

| Relation | Start | End | Meaning |
|-|-|-|-|
| `activation` | source | arrowhead at target | promotes, induces, recruits, activates |
| `inhibition` | source | perpendicular bar at target | inhibits, represses, retains, blocks |
| `binding` | source | small dot at target | physical binding or complex formation |
| `contains` | enclosure | no arrowhead | compartment or group membership |
| `sequence` | source | numbered arrow at target | ordered step in a process |
| `transport` | source | dashed arrow at target | movement between locations |
| `modification` | source | arrow with modification label | phosphorylation, cleavage, etc. |
| `association` | source | plain line | co-occurrence or correlation, no causal claim |

Never use an arrowhead for inhibition. Never use a T-bar for activation. If the source is ambiguous, use `association` and record the ambiguity.

## Layout

- Default flow is left-to-right by causal layer. A cycle is broken deterministically and flagged.
- Inhibitors, binders, and modifiers are placed one layer before their target, not at the far left, so the inhibitory link is short and readable.
- A compartment group encloses its members with a dashed rounded rectangle and a top-left label.
- Panels are laid out in a grid. Each panel gets at least the width/height its content needs; the canvas expands instead of letting panels overlap.
- Explicit `x`/`y` coordinates are used only when the source figure provides them. Otherwise the renderer assigns a layered layout.
- Node sizes grow with the wrapped label; labels must fit inside the node box.

## Labels

- Entity labels use the source wording; one line per text run where possible.
- Relation labels sit beside the line on a white backing rectangle; they must not sit on top of a node or another label.
- Keep edge labels short: "activates", "inhibits", "binds", "retains", "induces", "transports".
- Units belong on the axis label or the value, not in the entity name unless the source does so.
- Panel labels are capital letters A, B, C at the top-left of each panel.

## Color and legend

- Use a colorblind-safe palette (Okabe–Ito by default).
- One color per entity type; do not reuse a color for two categories in the same panel.
- The legend lists every entity type and every relation type actually used.
- Chart series colors must match the chart legend; if a series has an explicit color, keep it.
- Do not encode the same distinction with both color and a second redundant channel unless the source does.

## Scale bars

- Draw a scale bar only when the task or source states its value and unit.
- Keep the value label on the bar; do not infer a pixel-to-micrometre calibration from an image.
- The bar's drawn length is a layout choice; the label is the scientific statement.

## Charts

- Bar/grouped bar: categories on x, values on y, zero baseline for bar charts.
- Line: ordered categories on x; gaps for missing values; markers at measured points.
- Scatter: measured x/y pairs; do not connect points unless the source does.
- Axis ticks use rounded numbers; do not add precision beyond the source.
- A chart with no source values is not a chart; omit it or label it as a schematic with no numeric axis.

## Multi-panel figures

- Each panel has one message; the panel title says what it shows.
- Panel A is usually the mechanism/flow; panel B is the data/validation. Follow the task if it specifies otherwise.
- Keep a consistent font size and line width across panels.
- Do not let a node, arrow, or legend cross a panel boundary.
