# Real Harness image-tool call contract

The official tool name and parameter schema are environment-specific. Discover them from the running Harness and `environment/resources.yaml`; this Skill deliberately does not invent an API endpoint or tool schema.

## Before the call

1. Run `prepare` with the required base version, the **actual** loaded version, and the actual base-image path. A non-zero mismatch exit means stop before editing.
2. Open the source image and read the generated edit plan, request manifest, and prompt. Confirm target, modification, protected regions, and replacement assets against the case.
3. Use the source image itself plus an explicit target mask/region when the tool supports it. Keep any blending band outside protected content.

## Required call content

- Actual base image and its verified version identity.
- Target object/region and requested color, material, shape, or supplied-asset replacement.
- Protected regions and all non-target preservation requirements.
- Previous confirmed features that must remain visible.
- Candidate output path from the generation request.
- A request for one complete returned image, never advice alone.

After the real call, use `record-run` with the actual tool name and returned candidate. Record model/provider request ID only when reported; otherwise leave `unknown`. A prompt, request manifest, local mock, or successful exit without a returned image is not a model result.

## Review and repair

Open the returned image and its before/after comparison. Review the target, every protected region, inherited features, and blending. If repair is needed, make a narrowly scoped real-tool call using the same verified base and record the actual outcome. Do not switch to a more convenient base, overwrite an earlier version, or use the mock to hide an unavailable tool.

## Mock boundary

`mock-edit` refuses inputs without `synthetic: true`, supports only deterministic SVG recoloring, marks its provenance `tool_invoked: false`, and always finalizes as `partial`. It is only an implementation fixture, never an official image or score.
