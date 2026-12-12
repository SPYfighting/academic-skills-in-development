# Visual review and protection checklist

The Harness Agent must open both the immutable base and actual returned image, then write `visual_review_<version>.json` in the work directory before `finalize`. Copy identifiers and exact protected-region descriptors from the **current** plan/request only after inspecting those images; compute the two SHA-256 values from the current request manifest and returned candidate bytes.

Required shape (paths and hashes below are placeholders, not reusable values):

```json
{
  "synthetic": false,
  "reviewer": "harness-agent",
  "visual_inspection_performed": true,
  "status": "passed",
  "request_id": "current-plan-request-id",
  "request_sha256": "<64-lowercase-hex-sha256-of-generation_request.json>",
  "case_id": "current-case-id",
  "base_image": "/absolute/current/base-image",
  "base_sha256": "<64-lowercase-hex-sha256-of-base-bytes>",
  "base_version": "current-required-base-version",
  "actual_loaded_version": "current-actual-loaded-version",
  "new_version": "current-new-version",
  "candidate_path": "/absolute/current/returned-candidate",
  "candidate_sha256": "<64-lowercase-hex-sha256-of-candidate-bytes>",
  "protected_regions_verified": [
    {"element_id": "background", "description": "exact descriptor copied from current plan"},
    {"element_id": "object-b", "description": "exact descriptor copied from current plan"}
  ],
  "checks": {
    "target_modification": true,
    "protected_regions": true,
    "inherited_features": true,
    "blending": true,
    "comparison_reviewed": true
  },
  "notes": "What was actually inspected and any remaining limitation."
}
```

`protected_regions_verified` must be non-empty and cover every exact object/string descriptor in the current plan's `protected_regions` (order may differ). IDs alone are insufficient when the plan contains richer descriptors. A blank list, dropped region, substitute descriptor, zero/fake/stale hash, old request, wrong base path/hash/version, wrong candidate path/hash, or wrong new version is rejected. Merely writing all `checks` as `true` cannot bypass these bindings, and failed reviews never set QA `protected_regions` to `true`.

Check the requested color/material/shape/asset replacement, complete removal of old target attributes where relevant, protected and non-target content, labels, background, scientific structure, earlier confirmed changes, edge blending, scale, light/shadow consistency, and image readability. Pixel or structural checks can support this review but do not replace seeing the image.

Set `status: failed` and the relevant check to `false` when a defect remains. Do not write `passed` merely because the tool returned a file. A real-model run cannot become `success` without actual visual inspection; a synthetic run remains `partial` even when its structural checks pass.
