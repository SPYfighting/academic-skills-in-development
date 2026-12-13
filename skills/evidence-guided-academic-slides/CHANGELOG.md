# Changelog

## 1.1.0 — 2026-12-13 complete paper-section coverage

- Baseline: v1 commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`, attempt `158519`, score **67.6667**, no per-dimension summary. No official deduction cause is inferred.
- Added the sole v2 variable: explicit `question`/`method`/`result`/`limitation` coverage. Covered sections bind exact section pages and evidence; limited sections require an honest reason and forbid fabricated pages/cards.
- Expanded `evidence_map.json/.md`, plan validation, and build reporting with `paper_coverage` and coverage summaries. Missing declarations, detached coverage, and limited sections with content are rejected.
- Kept renderer, template inheritance, source-image byte binding, and local-edit algorithms unchanged; updated only v2 metadata propagation in the editor.
- Focused selftest: **7/7 passed**, with real four-page complete and three-page limited PPTX/PDF/PNG, local-edit and negative gates. Trace **84/84 usable**, CLI 0.1.61 valid. Preflight: **0 errors, 23 files, 126421 bytes**.
- No Git, dry-run, platform submission, official three-case run, or score extrapolation.

## 1.0.0 — 2026-12-13 first-round verification fixes

- Added the second-round manifest-integrity fix: the real sibling `figure_manifest.json` and `evidence_index.figure_assets` must have exactly equal `figure_id`/`path`/`sha256` projections, and every actual image digest is recomputed. Independent true-manifest path/hash tampering is rejected before build; inconsistent manifests are never copied.
- Extended the existing dynamic-contract variable without changing its scope: recursive JSON Schema `properties`/`required` traversal, retained legacy `output_contract` forms, required-missing `partial`, and a full real-artifact `build_result` status probe.
- Bound figure identity to manifest-time source bytes (`figure_id`, input path, SHA-256) and added plan-time actual-file digest verification. This is provenance binding, not general visual semantic recognition.
- Made local edits candidate-first and validation-gated; failed evidence/non-target checks leave no accepted-looking final or temporary PPTX in the edit output directory.
- Re-ran **18/18** local synthetic tests and real PPTX/PDF/PNG rendering; reviewed the regenerated previews. Regenerated trace: **260/260 usable events**, CLI-valid, all `reused:false`.
- Final shared preflight: **0 errors, 23 files, 117983 bytes**. No Git operation, official-case claim, dry-run, or platform submission was added.

## 1.0.0 — evidence-guided claim alignment

- Reused the MIT `research-paper-to-academic-ppt` v1.1.0 editable-deck/render/dynamic-result/degraded-delivery skeleton.
- Added expanded page-level evidence cards with exact quotes, claim/content hashes, asset bindings, and uncertainty.
- Added the sole v1 experimental variable: hard checks for numeric/unit support, page-specific figure/table labels, and causal-scope expansion.
- Added target-only text/notes editing with retained evidence cards, non-target semantic-object comparison, and parent/child `versions.json`.
- Kept template fallback and LibreOffice/PyMuPDF rendering as fixed delivery gates, not additional innovation variables.
- Unified package audit and truthful failed-result smoke in `scripts/preflight.py --smoke`; retained `/skills/weekly-skill` and `/app/submission` paths.
- Added synthetic paper/template/edit fixtures and the now-current 18/18 passing local positive/negative/failure checks, including real LibreOffice 26.2.4.2 PPTX→PDF→PNG rendering and visual review.
- Corrected the inherited picture-placement fallback after visual review exposed overlap; the source figure is now contained without crop/distortion and a geometry regression assertion guards text/figure overlap. This is a delivery-gate fix, not another innovation variable.
- Validated the now-current 260-event real selftest trace with Playground `trace validate`; no official case, whiteboard, score, Git operation, platform submission, or GitHub availability is claimed.
