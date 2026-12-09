# Rendered visual QA

Programmatic QA cannot prove visual quality. After `all`, open `visual_qa/page-1.png` and inspect the final PDF render at its intended physical width.

## Per-panel checklist

- Panel label and order match the figure contract.
- Title, axis labels, tick labels, legend, n and error labels do not collide.
- No text or artist is clipped at the canvas edge.
- Fonts remain legible at 89 mm single-column or 183 mm double-column width.
- Repeated categories use consistent colors, markers, line styles and terminology.
- Error definition and replicate unit are visible or stated in the caption.
- Dense heatmaps omit unreadable cell annotations rather than shrinking text.
- The figure has one clear visual hierarchy; no panel is redundant.

## Recording

- If inspected: record pass/fix findings in the final response and rerun `all` after plan changes.
- If not inspectable: state `visual review not performed`; do not claim visual approval.
- `visual_qa/visual_qa.json` always starts as `rendered_pending_agent_review`; it is not an automatic certification.
