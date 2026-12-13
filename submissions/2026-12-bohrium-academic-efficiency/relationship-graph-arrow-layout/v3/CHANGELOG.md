# Changelog

## 1.2.0 — endpoint-topology preservation v3

- Bound every route start/end to an explicit stable port on the original source/target node; ports carry side, normalized offset, and current coordinates.
- Added node-move/resize synchronization that updates incident port coordinates and route endpoints without changing graph relations or label-only moves.
- Added fail-closed checks for wrong node bindings, stale coordinates, detached endpoints, identical self-loop endpoints, layout/manifest drift, SVG route drift, and arrow-marker direction errors.
- Preserved v2 routing, labels, dynamic result contract, and real-image-tool workflow; no crossing-elimination or scientific-layout algorithm was changed.
- Passed 20/20 local synthetic tests, including nine-node/twelve-edge dense SVG/PNG, crossings, self-loop, bidirectional edges, long labels, and eight negative tampering cases. Shared static preflight and read-only empty-directory smoke passed with 17 text files.
- Planned tag `relationship-graph-arrow-layout-v1.2.0`; v3 has not been submitted and has no official score.

## 1.1.0 — geometric fidelity v2

- Added canvas-bounded, node-avoiding routes for self-loops, multihop, feedback, same-level, and parallel edges.
- Unified SVG/PNG label positions and bounding boxes; overlap remains a non-blocking warning.
- Reversed bidirectional start markers and added deterministic layout geometry QA.
- Added safe dotted output-contract population with explicit nulls and authoritative-field protection.
- Anchored installed Skill paths and added a standard-library synthetic preflight smoke.
- Validated by 16/16 synthetic tests. Official attempt `157566` finished at **88/100** (`scoreIsFinal=true`), delta **+1** over v1; this made v2 the champion baseline for v3.

## 1.0.0 — local v1 baseline

- Added Graph-first manifest normalization and validation.
- Added target-orientation layout planning.
- Added real-tool generation request and provenance instructions.
- Added edge-by-edge visual review contract.
- Added dynamic `result.json` assembly and text-package QA.
- Added deterministic local mock renderer for synthetic tests only.
- Official attempt `156830` finished at **87/100** (`scoreIsFinal=true`).
