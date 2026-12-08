# Sources and licenses

This Skill is a new implementation for the Bohrium Playground research-data-visualization workorder.

## Adapted workflow

- `source-bound-schematic` in [SPYfighting/academic-skills-in-development](https://github.com/SPYfighting/academic-skills-in-development), commit `cf54718`, MIT license. Adapted concepts: discover the real case schema before execution, preserve honest partial outputs, fill every `output_contract` field, record source/uncertainty/change evidence, and run export QA. The statistical charting and data-loading code in this Skill is new; the schematic SVG renderer was not copied.

## API and design references (no source copied)

- Matplotlib 3.11 documentation: constrained layout, static SVG/PDF/PNG backends, `rcParams`, and font configuration. https://github.com/matplotlib/matplotlib/tree/v3.11.2
- Seaborn 0.13.2 documentation: categorical error-bar semantics and statistical visualization guidance. https://github.com/mwaskom/seaborn/tree/v0.13.2

Third-party libraries retain their own licenses. The repository root MIT license applies to the original code in this Skill.
