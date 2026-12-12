# Real Harness image-call evidence

1. Discover the runtime's actual image edit/generation tool from its available tools and `environment/resources.yaml`; do not assume an API schema.
2. Pass the real source image and complete exact-label contract. Include language bindings, protected IDs/text, qualifiers, and layout constraints.
3. Save the actual returned image. Record only observed tool name, model, and request ID; unavailable metadata stays null.
4. Record SHA-256 for both source and returned image. The validator requires a nonsynthetic `harness-image` run that binds those exact hashes.
5. Open the returned image. A successful tool response alone is not visual or label success.
6. A local mock, copied expected label list, or prompt without a returned image cannot satisfy this gate.

For raster images, `rendered_labels.json` is a visual transcription made after opening the final image. It is not OCR and must include unexpected labels/languages as well as expected ones. Any unresolved drift or added artifact belongs in `visual_review.json` limitations or failures.
