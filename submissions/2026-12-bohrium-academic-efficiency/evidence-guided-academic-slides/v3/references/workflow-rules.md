# Evidence, local-edit, template, and QA rules

## Evidence cards and claim gate

- Every page has one claim and at least one evidence ID; every card points to an actual PDF page and exact quote/caption.
- v0 checks source/card presence and quote location. v1 additionally checks number/unit support, page-specific figure/table labels, asset binding, and strong causal wording.
- Relative percent and percentage points are distinct. Do not round or add significance/uncertainty values absent from the source.
- A figure/table label in the title, claim, bullets, or notes must occur in that page's cited cards. `figure_path` requires a bound `figure_id` and an actual input image.
- A schematic or placeholder is not experimental data. A bitmap may be cited as-is; it is not a source for invented redraw values.
- Causal lexical checks are conservative safeguards, not proof of causal identification. Ambiguous study design requires qualified wording and review.

## Local edit

- Edit only the requested page's title, claim, bullets, and notes; retain every previous evidence ID and unchanged evidence card.
- Do not change source figure binding, layout, page order, master, or non-target pages.
- Compare non-target shape identity/type/text/geometry/image hash and notes after save/reopen. Save a new version and preserve the parent.
- Re-run the evidence gate and real rendering for the edited deck.

## Template and notes

- Prefer supplied master/layout/placeholders. Record editable textbox/picture fallback and mark template compliance partial.
- Do not globally change footer, page number, colors, or font hierarchy for a local edit.
- Notes provide transition, emphasis, conditions/limitations, and backup evidence rather than repeating slide text.

## Rendering and result

- Save editable PPTX and core evidence/version records first; render that exact file.
- Record actual renderer command/version, PDF page count, per-page PNG dimensions/nonwhite pixels/content bounds, and hashes.
- Inspect overflow, clipping, overlap, missing glyphs, font substitution, and figure legibility. Pixel checks do not certify scientific quality.
- Remove stale previews before each render. Renderer failure preserves core artifacts and yields `partial`; core loss yields `failed`.
- Generate `result.json` from the actual `output_contract`, not from example keys.
