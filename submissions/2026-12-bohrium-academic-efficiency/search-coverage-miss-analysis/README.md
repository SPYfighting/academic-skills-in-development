# Snapshot coverage and miss analysis v1

A deterministic Skill for measuring literature-search coverage against an independent frozen reference set, attributing misses with evidence, and evaluating supplemental searches inside a supplied snapshot.

## Features

- frozen reference-set hash and explicit denominator policy;
- DOI/PMID/PMCID and title-author-year matching with one credit per reference;
- query/source hit matrix and recall@k;
- evidence-gated miss taxonomy;
- supplemental-search marginal gain and stopping reason;
- sensitivity analysis for unavailable/retracted references;
- retained reference-graph audit and idempotent incremental replay;
- `result.json`, `qa.json`, and `coverage.csv` exports.

## Requirements

Python 3.10+; standard library only. No network, API key, installation, or personal files.

## Quick start

```bash
python3 coverage.py --case case.json --output result.json
```

See [SKILL.md](SKILL.md) and [examples/case.example.json](examples/case.example.json).

## Method

The Harness agent discovers real schemas and normalizes source-specific fields. `coverage.py` freezes the reference set, matches candidates in tiers, computes coverage, classifies misses, evaluates only supplied supplemental candidates, and audits graph/incremental state.

## Limits

No live database queries or global recall/novelty/latest-publication claims. No full-text reading, fabricated citations/retractions/status, or human review. Fuzzy matches remain uncertain. Local synthetic validation is not an official score.

## Version

1.0.0 — v1 baseline. See [CHANGELOG.md](CHANGELOG.md).
