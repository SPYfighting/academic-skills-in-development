# Figure contract

A figure is a visual argument. Before rendering, record a short contract in `plan.json` or let `all` draft it from the task.

```json
{
  "figure_contract": {
    "core_question": "What scientific question does this figure answer?",
    "core_conclusion": null,
    "archetype": "quantitative_grid",
    "target_width_mm": 183,
    "target_height_mm": null,
    "dpi": 300,
    "export_formats": ["svg", "pdf", "png"],
    "hero_panel": "chart_001",
    "panels": [
      {"panel": "A", "chart_id": "chart_001", "role": "primary", "unique_contribution": "main effect"},
      {"panel": "B", "chart_id": "chart_002", "role": "supporting", "unique_contribution": "distribution or robustness"}
    ],
    "statistical_notes": {"error": "sd", "significance": null, "sample_size_required": true},
    "review_risks": ["uncertainty definition", "small n", "color accessibility"]
  }
}
```

Rules:

- One figure, one core question. Do not invent a causal conclusion from descriptive data.
- Every panel must provide unique evidence; duplicate chart type + columns + x/y/hue signatures are flagged.
- The primary panel gets the clearest position; supporting panels stay visually quieter.
- Target width is physical: 89 mm single column or 183 mm double column by default.
- Statistical notes, source traceability and review risks are part of the figure, not optional cleanup.
