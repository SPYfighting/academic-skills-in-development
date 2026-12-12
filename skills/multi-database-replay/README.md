# Source-bound multi-database replay v1

A deterministic Skill for merging finite Crossref, Europe PMC, and publisher response snapshots with full field provenance and honest snapshot coverage.

## Features

- source-specific response adapters and configurable field maps;
- field-level source/query/raw-pointer provenance;
- exact identifier deduplication with conflict detection;
- conservative fuzzy duplicate review flags;
- stable field merging with visible conflicts;
- per-source/per-query/per-field snapshot coverage;
- retained reference-graph audit without live citation claims;
- idempotent incremental event or snapshot replay;
- `result.json`, `qa.json`, and `merged.csv` exports.

## Requirements

Python 3.10+; standard library only. No network, API key, installation, or personal files.

## Quick start

```bash
python3 replay.py --case case.json --source crossref=crossref.json --source europepmc=europepmc.json --output result.json
```

Embedded responses in `case.json` are also supported. See [SKILL.md](SKILL.md) and [examples/case.example.json](examples/case.example.json).

## Method

The Harness agent discovers real schemas and writes any non-standard `field_map`. `replay.py` normalizes fields, groups exact identities, preserves conflicts, merges by configured priority, summarizes snapshot coverage, traverses only supplied graph edges, and replays organizer-local incremental states.

## Limits

No live database queries or global recall/novelty/latest-publication claims. No full-text reading, citation facts, retractions, or publication status beyond supplied fields. Fuzzy matches require review. Local synthetic validation is not an official score.

## Version

1.0.0 — v1 baseline. See [CHANGELOG.md](CHANGELOG.md).
