# Sources and licenses

This Skill is a new implementation for the Bohrium Playground research-data-visualization workorder.

## Adapted workflow

- `source-bound-schematic` in [SPYfighting/academic-skills-in-development](https://github.com/SPYfighting/academic-skills-in-development), commit `cf54718`, MIT license. Adapted concepts: discover the real case schema before execution, preserve honest partial outputs, fill every `output_contract` field, record source/uncertainty/change evidence, and run export QA. The statistical charting and data-loading code in this Skill is new; the schematic SVG renderer was not copied.

## API and design references (no source copied)

- Matplotlib 3.11 documentation: constrained layout, static SVG/PDF/PNG backends, `rcParams`, and font configuration. https://github.com/matplotlib/matplotlib/tree/v3.11.2
- Seaborn 0.13.2 documentation: categorical error-bar semantics and statistical visualization guidance. https://github.com/mwaskom/seaborn/tree/v0.13.2

Third-party libraries retain their own licenses. The repository root MIT license applies to the original code in this Skill.

## v3 figure-design and visual-QA references (no source copied)

- K-Dense Scientific Agent Skills, commit `06ce43d059369d7e1d7c3dad9f9df57c120f9368`, MIT. Adapted concepts: define evidence/destination before coding, honest encoding, exact physical dimensions, rendered-file metadata and palette/contrast screening, and the boundary that automated reports are not compliance certification.
- TingxiYu/academic-figure-skill, commit `1df9940dd01ac939f072b12fe28d6353b79b90f9`, Apache-2.0. Adapted concepts: five-point figure contract, unique panel evidence, anti-redundancy, multi-panel hierarchy, and multi-pass QA.
- harangju/agent-lab, commit `34133b94b9fe9d9606d83f70e13072a47707efec`, MIT. Adapted concept: mandatory rendered-PDF visual inspection at final print size.
- davila7/claude-code-templates, commit `ac80012c31537c54408833f907c9aa034d9dab38`, MIT. Adapted concept: separate publication style presets and export helpers from plotting logic.

The v3 implementation is original Python code. No third-party source files were copied.
