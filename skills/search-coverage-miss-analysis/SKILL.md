---
name: snapshot-coverage-miss-analysis
description: Measure literature search coverage against an independent frozen reference set, classify misses with evidence, and evaluate supplemental searches within a supplied snapshot. Use when a case provides known relevant references, candidate results, query metadata, and optional retained graph/incremental states; produces hit matrices, recall, miss taxonomy, marginal gain, residual misses, QA, and CSV exports. Does not query live databases or claim global recall.
---

# Snapshot coverage and miss analysis

## Purpose

Close the loop from an independent known-reference set to coverage, miss attribution, supplemental search, and residual-miss review. The denominator is frozen before matching and never derived from retrieved results.

Use this Skill for finite snapshot evaluation. Do not use it to claim live database coverage, global novelty/latest publication, full-text review, formal systematic-review decisions, or human review.

## Inputs

Read `/input/case.json`, `/input/task.md`, and `environment/resources.yaml` when present. Discover:

- `case_id`, `reference_set`/`known_set`/`gold`;
- `candidates`/`results`/`records`;
- `queries` with source, fields, time window, status, and limit;
- optional `supplemental_searches` with snapshot candidates;
- `cutoffs`, `fuzzy_threshold`, `max_supplemental_rounds`;
- `reference_graph`, `graph_max_depth`, `incremental_states`;
- the real `output_contract`.

Reference records should preserve id, title, authors, year, DOI/PMID/PMCID, source, inclusion reason, and input availability. Candidate records should preserve source, query id, rank, and identifiers.

## Run

```bash
python3 coverage.py --case /input/case.json --output /app/output/result.json
```

The script uses only the Python standard library and makes no network requests.

## Outputs

- `/app/output/result.json`
- `/app/output/qa.json`
- `/app/output/coverage.csv`

The result includes the frozen reference hash and denominator policy, duplicate reference groups, candidates, query/source hit matrix, baseline and final matches, initial and residual misses, supplemental-search marginal gains, recall@k, sensitivity excluding unavailable items, retained-graph audit, incremental replay, automated review audit, uncertainty, and all discoverable `output_contract` fields plus `case_id`.

## Matching and denominator rules

- Exact normalized DOI, PMID, or PMCID is the strongest tier.
- Exact normalized title + author overlap + compatible year is the next tier.
- Fuzzy title + author + year is `uncertain`, not a hit.
- A reference is credited at most once; duplicate candidates cannot claim multiple references.
- Unavailable/retracted references remain in the primary denominator when supplied as known relevant; a separate sensitivity denominator excludes them.
- Missing is never treated as irrelevant.

## Miss taxonomy

Use only evidence-supported categories:

- `term_variant`: a supplied supplemental snapshot query matches the reference.
- `field_restriction`: input shows the relevant term only outside the queried field.
- `time_window`: reference year is outside an explicit query window.
- `source_snapshot_absence`: evidence is limited to absence from one supplied source snapshot.
- `identifier_anomaly`: conflicting/fuzzy identity blocks a reliable match.
- `input_unavailable`: input explicitly marks retracted/unavailable/withdrawn.
- `unknown`: evidence is insufficient.

## Supplemental search and stopping

Evaluate only candidate records supplied for each supplemental search. Record query hash, source/fields/time window, new unique reference hits, marginal gain, and uncertain matches. Stop at the configured round budget or when a round adds no new hits. A plateau is not proof of completeness.

## Self-check

1. Reference input count equals canonical references plus duplicate members.
2. Every reference has a hit or residual miss.
3. Coverage numerator never exceeds the frozen denominator.
4. Every hit has a candidate id, source, query, and match tier.
5. Every miss category has evidence or is `unknown`.
6. Supplemental gains are relative to baseline and do not double-count.
7. Graph edges come only from the input; references are not auto-included.
8. Incremental replay is hash-stable.
9. `result.json` preserves `case_id` and all discoverable contract fields.
10. Partial/failed states remain visible.

## Boundaries

No live queries, global recall/novelty/latest-publication claims, full-text reading, fabricated citations/retractions/status, or human review. Local synthetic tests demonstrate implementation behavior only.
