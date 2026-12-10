# Sources and notices

This is a new, self-contained Python/text implementation. No external source code, fonts, images, model weights, credentials, or third-party binaries are bundled. All example science and SVG artwork are synthetic and hand-written for this package.

The following works were read for workflow/specification ideas; no code or expressive text was copied:

1. **W3C Scalable Vector Graphics (SVG) 2**, Candidate Recommendation Snapshot, 2026-10-06. <https://www.w3.org/TR/2026/CR-SVG2-20261006/> and license <https://www.w3.org/copyright/software-license/> (W3C Software and Document License, 2023). Used concepts: XML vector structure, styleable graphics, live text/tspan, and scalable resolution-independent output.
2. **Anthropic `canvas-design` Agent Skill**, repository <https://github.com/anthropics/skills>, file <https://github.com/anthropics/skills/blob/ef740771ac901e03fbca3ce4e1c453a96010f30a/skills/canvas-design/SKILL.md>, confirmed path-commit `ef740771ac901e03fbca3ce4e1c453a96010f30a`, Apache License 2.0 (`skills/canvas-design/LICENSE.txt`). Used ideas only: separate a shared visual philosophy from individual canvases, then inspect/refine actual output. The scientific mapping, model-provenance requirements, and deterministic QA here are new.
3. **Nicolas P. Rougier, Scientific Visualization: Python + Matplotlib**, <https://github.com/rougier/scientific-visualization-book>, confirmed repository commit `62fa569f30333c817c13e4dc757877c1192fd15a`. Book: CC BY-NC-SA 4.0; code: BSD-2-Clause, as stated in `LICENSE.txt`. Read for explicit figure styling, typography, color, and layout organization. No book/code content is included; no noncommercial/share-alike material is incorporated.
4. **Author's own `source-bound-schematic` Skill**, public repository <https://github.com/SPYfighting/academic-skills-in-development/tree/main/skills/source-bound-schematic>, MIT license, local snapshot read 2026-12-09 (commit not confirmed). Adapted QA ideas only: inspect SVG live text/semantic ids, preserve editable source, separate deterministic structural checks from visual review. No script was copied; this package's series mapping, style tokens, model-run gate, and output-contract logic are new.

Optional runtime renderers and image models remain external and retain their own licenses/terms. Redistribution of this package is under the bundled MIT `LICENSE`.
