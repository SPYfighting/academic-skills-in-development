# Real image-tool call contract

The official tool name and parameter schema are environment-specific. Discover them from the Harness and `environment/resources.yaml`; do not hard-code a guessed API.

## Required call content

- Operation: edit/correct/re-layout the supplied relationship diagram.
- Source image: the actual case image, not only its filename.
- Graph manifest: every node ID/label and edge ID/source/target/arrow type/label.
- Layout plan: target orientation, node positions, connector endpoints, and allowed changes.
- Preservation rules: no deleted nodes/labels/relations; no invented science; exact text.
- Output: one complete modified image at the requested path.

## Provenance record

After the call, write `/app/work/generation_runs.json` with the actual tool name, model if reported, request id if reported, returned file, status, and errors. Use `unknown` for unreported values. A failed call remains failed; a prompt file is not a generation record.

## Review and repair

Inspect the returned image against the manifest. If an edge is wrong, make a targeted repair call with the same graph contract and the specific defect. Stay within 64 requests / 900 seconds / 16384 tokens per response. Do not stack unrelated changes into a repair.

## Synthetic mock boundary

`graph_skill.py mock-render` is a deterministic local test fixture. It creates SVG/PNG and a synthetic review for implementation tests only. It must never be used to claim an official model call or official visual quality.
