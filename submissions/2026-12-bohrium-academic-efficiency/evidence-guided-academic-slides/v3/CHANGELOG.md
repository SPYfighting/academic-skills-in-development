# Changelog

## 1.2.0 — 2026-12-13 non-blocking paper-section coverage

- Restarted from the complete v1 `outputs/v1/submission` baseline (task-recorded commit `fe698c5e583aedcaa2125a7f82ae2ff6732c2fd0`), not from v2. Historical task record: v1 attempt `158519` scored 67.6667; v2 attempt `159330` scored 65.6667. No official deduction cause is inferred.
- Added `paper_coverage.json/.md` for question/method/result/limitation: source presence and basis, source/reviewed pages, exact source evidence, slide pages, covered evidence, and uncovered evidence IDs.
- Added `covered`, `limited`, and `partial` visibility states. Source-reviewed absence warns and preserves the PPTX; present-but-uncovered evidence emits `paper_section_uncovered`; unknown or malformed coverage remains a non-blocking warning.
- Kept coverage diagnostics out of the unchanged v1 `errors` gate. Coverage alone cannot delete/reject a PPTX or turn a valid core delivery into `failed`; final warnings produce `partial` as appropriate.
- Retained v1 page evidence cards, numeric/unit/figure/causal checks, figure manifest and actual-byte SHA-256 binding, template/render behavior, and candidate-first local editing.
- Focused selftest: **7/7 passed** with real complete, limited, uncovered, and locally edited PPTX/PDF/PNG. Wrong-number, evidence-detachment, and image-byte negative controls remained closed. Trace **98/98 usable**, CLI 0.1.61 valid. Shared preflight: **0 errors, 24 files**. No Git operation, dry-run, official-case claim, platform submission, or score prediction was added.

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
