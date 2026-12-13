# Exact-label and visual QA contract

## Binding

Each target label has a unique `label_id`, one or more explicit language bindings, exact input-given `target_text`, a target region, and font constraints. A bilingual binding needs separately given English and Chinese strings. `required_substrings` can bind qualifiers per language; exact full-string comparison remains the primary check.

## Measurement

Soft wrapping retains ordered slices of the original string and never deletes or reorders characters. Explicit input `\n` characters remain distinguishable from automatic soft breaks: mock tspans carry `data-break-before="explicit"`, `"soft"`, or `"none"`, and SVG extraction restores only explicit breaks. Font size may decrease only to `min_size`. Estimated width/height must fit the allocated region. Label regions must not overlap one another, protected regions, or the source canvas boundary. For PNG, an explicit local font path and hash are required, Unicode cmap coverage is checked for every target codepoint, and actual Pillow glyph bounds must fit before drawing. These checks still do not replace final visual review.

## Canvas lock and non-target objects/pixels

The v1 binding and v2 SVG path above are unchanged. v3 adds only deterministic local-font rendering for nonrotated RGB/RGBA PNG. Keep original SVG `width`/`height`/`viewBox` and all non-target DOM objects/attributes, or original PNG dimensions, encoded RGB/RGBA mode, and every pixel outside declared target regions. Whole-image generation/replacement and final generative provenance fail. The SVG audit excludes only actual target text nodes and the non-rendering `data-non-target-id` audit binding; all other source/final differences fail. The PNG audit decodes actual files rather than trusting a sidecar boolean. JPEG is explicitly refused under lossy re-encoding; unsupported formats/modes fail closed.

## Post-render comparison

- SVG: read actual text nodes carrying `data-label-id` and `data-language`.
- Official raster: open the actual image and visually transcribe actual labels into a final-image-hash-bound `agent-visual-transcription` report. Synthetic fixtures may use `deterministic-raster-command`, which is explicitly not OCR or observed visual evidence.
- Compare exact strings and the complete expected/actual pair sets. Detect character differences, qualifiers, unexpected languages, duplicates, and missing labels.
- For actual SVG non-target text, use `data-non-target-id` or an expected `id`, compare exact characters, and audit all remaining text nodes. Missing/omitted/changed text, duplicate or unknown IDs, and unclassified extra text fail. Nodes already classified as target labels are not unexpected non-target text.
- Missing images and external `--image` paths still yield complete failed audit/QA/result artifacts; an external file is never listed as an output-package artifact.
- The v0 control disables only target-label comparisons; it does not change rendering, layout, non-target checks, or visual review.

## Visual review

Check all target labels and protected element IDs. Explicitly record non-target preservation, overflow freedom, overlap freedom, image hash, and limitations. Inspect scientific symbols, line breaks, font substitution, axis/legend text, colors, shapes, and relations. Source strings, measurements, and tool metadata cannot substitute for this review.
