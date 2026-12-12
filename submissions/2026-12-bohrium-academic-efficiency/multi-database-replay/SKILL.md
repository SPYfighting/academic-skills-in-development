---
name: source-bound-multi-database-replay
description: Replay finite Crossref, Europe PMC, and publisher response snapshots into one traceable merged literature set. Use when a case supplies source responses, query metadata, a retained reference graph, and organizer-local incremental states; produces field provenance, duplicate/conflict groups, snapshot coverage, graph audit, idempotent state replay, and honest partial results. Does not query live databases or claim global recall.
---

# Source-bound multi-database replay

## Purpose

Merge heterogeneous literature response snapshots without losing source identity, field meaning, conflicts, or coverage gaps. The Harness agent discovers the real case manifest and non-standard field mappings; `replay.py` performs deterministic adaptation, deduplication, merging, coverage, graph, and incremental-state audits.

Use this Skill for finite snapshot replay. Do not use it to claim live database coverage, global novelty/latest publication, full-text reading, citation facts, or retraction status not present in the input.

## Inputs

Read `/input/case.json`, `/input/task.md`, and `environment/resources.yaml` when present. Discover:

- `case_id`, `sources`, `queries`, `output_contract`;
- each source id/type and embedded `response`, or an external response file;
- optional `field_map`, `source_priority`, and `fuzzy_threshold`;
- `reference_graph` and `graph_max_depth`;
- `incremental_states` as events or ordered snapshots.

Supported source types: `crossref`, `europepmc`/`europe_pmc`, and `generic` publisher JSON. External responses use `--source SOURCE_ID=PATH`.

## Run

```bash
python3 replay.py \
  --case /input/case.json \
  --source crossref=/input/crossref.json \
  --source europepmc=/input/europepmc.json \
  --output /app/output/result.json
```

If responses are embedded in `case.json`, omit `--source`. The script uses only the Python standard library and makes no network requests.

## Outputs

- `/app/output/result.json`
- `/app/output/qa.json`
- `/app/output/merged.csv`

The result contains source/query status, every raw record, field-level provenance, exact-identifier duplicate groups, fuzzy review groups, identifier conflicts, merged records, snapshot coverage, retained-graph audit, incremental replay, uncertainty, change log, and all discoverable `output_contract` fields plus `case_id`.

## Deterministic rules

- Exact normalized DOI/PMID/PMCID matches merge unless another identifier conflicts.
- Fuzzy title + author + compatible year matches are flagged for review, not silently merged.
- Field values are selected by case-configured source priority, then completeness, then stable record id. All conflicts remain visible.
- Coverage is explicitly limited to the provided snapshot.
- Reference traversal uses only supplied retained edges and records missing endpoints, isolated nodes, depth, and truncation.
- Incremental replay is event-based or snapshot-diff based, idempotent, and hash-stable.

## Self-check

1. `raw_record_count` equals the total member count across merged records.
2. Every chosen merged field has provenance to a source/query/raw pointer.
3. Identifier conflicts are not silently merged.
4. Coverage says `provided snapshot only; not global recall`.
5. Graph edges come only from the input.
6. Repeated incremental replay produces the same state hash.
7. `result.json` preserves `case_id` and every discoverable `output_contract` field.
8. Partial or failed sources remain visible; never relabel partial as success.

## Boundaries

No live queries, service-limit bypass, full-text reading, formal systematic-review decisions, fabricated citations, retractions, publication status, or human review. Local synthetic tests demonstrate implementation behavior only.
