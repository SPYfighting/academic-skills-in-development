# Analysis plan schema

The generated template is advisory. The actual task and data dictionary are authoritative. All paths are relative to the real input root and may not escape it.

## Top level

```json
{
  "case_id": "copy exact discovered id",
  "title": "task-specific title",
  "sources": [],
  "units": {"outcome_column": "mg"},
  "confidence": 0.95,
  "seed": 20261209,
  "bootstrap_samples": 1000,
  "analyses": [],
  "figures": [],
  "contract_values": {},
  "requirement_bindings": {},
  "pending_human": []
}
```

`units` values must come from supplied evidence. Use `null` when unknown. `confidence` applies to CIs. The seed makes resampling reproducible; it does not make a scientific design valid.

## Compiled task requirements and preflight

Run `scripts/preflight.py --input <input> --work <work>` without `--plan` before drafting. It writes `task_contract.json`, preserving each visible non-heading task line as `REQ-Lnnn` with exact source text and listing all output-contract leaves. It does not infer scientific meaning.

Bind every requirement in the plan:

```json
{
  "requirement_bindings": {
    "REQ-L001": {
      "disposition": "planned",
      "analyses": ["compare"],
      "figures": ["groups"],
      "artifacts": ["report.md", "result.json:quality"],
      "contract_fields": ["analysis", "quality"],
      "note": "How these declared targets cover this exact task requirement"
    }
  }
}
```

`disposition` is `planned`, `not_applicable`, or `pending_human`. Planned bindings need at least one target and a `note`; the other dispositions need a specific `reason`, and pending requirements also need a top-level `pending_human` entry. Analysis/figure/contract references must exist. These are structural checks only: the Agent remains responsible for scientific coverage and must not invent a design, unit, pairing, or method to satisfy the gate.

Run the same command with `--plan <analysis_plan.json>` after review. `status=passed` is required before execution. The runner enforces matching plan, task, and case-profile hashes and exports `plan_review.md` plus `analysis/task_contract.json`.

## Sources

CSV/TSV:

```json
{"id":"main","path":"data.csv","type":"csv","key_columns":["subject_id"],"duplicate_policy":"report"}
```

Optional `encoding` and `delimiter` are supported. `duplicate_policy` is `report` or explicitly authorized `drop_exact_first`.

SQLite:

```json
{"id":"main","path":"study.db","type":"sqlite","table":"measurements","duplicate_policy":"report"}
```

Alternatively provide one read-only `query` beginning with SELECT or WITH. The actual query is saved. JSON input must be tabular and readable by `pandas.read_json`.

## Analyses

### Descriptive

```json
{"id":"describe","type":"descriptive","dataset":"main","columns":["value"],"group_by":"group"}
```

Omit `group_by` for overall summaries. Omit `columns` to use columns already inferred as numeric by pandas.

### Independent groups

```json
{"id":"compare","type":"group_comparison","design":"independent","dataset":"main","outcome":"value","group":"group","group_order":["A","B"],"method":"auto","measurement_level":"continuous","pairwise":true}
```

Methods: `auto`, `welch_t`, `student_t`, `mannwhitney`, `anova`, `welch_anova`, `kruskal`. Use only design-compatible methods. `group_order` determines the contrast direction.

### Paired wide

```json
{"id":"paired","type":"group_comparison","design":"paired_wide","dataset":"main","before":"pre_value","after":"post_value","outcome":"post_value","method":"auto","measurement_level":"continuous"}
```

Difference direction is after minus before. Methods: `auto`, `paired_t`, `wilcoxon`.

### Paired long

```json
{"id":"paired","type":"group_comparison","design":"paired_long","dataset":"main","outcome":"value","group":"time","subject_id":"subject","condition_before":"pre","condition_after":"post","method":"auto"}
```

Exactly one row per subject-condition is required. Duplicate keys are not averaged or silently dropped.

### Categorical association

```json
{"id":"association","type":"categorical_association","dataset":"main","row":"arm","column":"response","row_order":["A","B"],"column_order":["yes","no"],"method":"auto"}
```

Methods: `auto`, `chi_square`, `fisher_exact` (2×2 only). Input rows are observations; the pipeline constructs and exports the count table.

### Correlation

```json
{"id":"correlation","type":"correlation","dataset":"main","x":"dose","y":"response","method":"auto","measurement_level":"continuous"}
```

Methods: `auto`, `pearson`, `spearman`. Complete x/y pairs are used and counted.

## Figures

Figures are optional and must be requested/planned, not decorative additions.

```json
{"id":"groups","type":"group","dataset":"main","outcome":"value","group":"group","group_order":["A","B"],"title":"Observed values"}
```

Types:

- `group`: boxplots plus deterministic jittered raw observations;
- `paired`: one line per complete pair with `before` and `after`;
- `categorical`: within-row proportions with `row` and `column`;
- `histogram`: one numeric `column` and optional `bins`.

PNG and editable SVG are written from the same loaded data. Units appear on group axes when known.

## Generated interpretation records

No additional plan field is required. After each planned analysis, `analyze.py` attaches an `interpretation_record` generated solely from that result and writes all records to `analysis/interpretation_index.json`. This applies to descriptive, completed, limited, and failed analyses. The record contains exact copies of the parent statistic/df/p, estimate/CI and effect-size/CI, plus arithmetic direction, units/dimensionless meaning, p-value interpretation, warnings, and a cautious narrative. It does not recompute statistics or infer design, units, pairing, endpoint valence, exclusions, methods, practical importance, or causality.

The report includes each narrative. `verify.py` rejects missing cards, numerical mismatches, incorrect direction/unit bindings, missing report narratives, and stale indexes. Preserve limited/failed cards and their limitations rather than editing them into apparent success.

## Contract references

Map original `output_contract` fields to current-run objects, never hand-copied numbers:

```json
{
  "descriptive_statistics": "$analysis.describe",
  "primary_result": "$analysis.compare",
  "primary_p": "$analysis.compare.p_value",
  "report": "$artifact.report"
}
```

Nested contract paths use dots or slashes. Unmapped common fields (sources, quality, changes, cleaned data, figures, effect sizes, CIs, interpretations, report) use explicit defaults. Required unresolved fields remain null, appear in `contract_gaps`, and produce partial status. `case_id` and honest `status` cannot be overridden by aliases.
