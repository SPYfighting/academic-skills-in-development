# Deterministic local-render and auxiliary model evidence

1. Prefer the packaged SVG local renderer or an actually available deterministic text/vector editor. Do not assume a raster library or font exists.
2. Keep the source canvas and change only target text objects/regions. Never submit a generative whole-image response as the final artifact.
3. Record the final `deterministic-vector` or `deterministic-raster` run, `whole_image_replacement: false`, and SHA-256 for both source and final image. Validation requires this exact binding for nonsynthetic runs.
4. Open the returned final image. A successful renderer response alone is not visual, font, layout, or label success. Official local rendering starts `unreviewed` until this inspection is recorded.
5. A local fixture, copied expected label list, or prompt without an actual image cannot satisfy the gates. Synthetic fixtures remain partial.

## Restricted generative assistance

A generative model may only repair local background strictly inside a target rectangle when deterministic cleanup cannot preserve the source. Crop/mask the patch to that rectangle, composite it deterministically onto the original source, and record the auxiliary call truthfully. The final output hash must belong to the deterministic composite, not the model's whole-image response. Final canvas dimensions and every non-target pixel/object still undergo independent validation.

For raster images, `rendered_labels.json` is a visual transcription made after opening the final image. It is not OCR and must include unexpected labels/languages as well as expected ones. Any unresolved drift or added artifact belongs in `visual_review.json` limitations or failures.
