# Notice

This Skill was written for the December 2026 Bohrium Playground research data-cleaning challenge. The executable implementation and synthetic example are original to this submission. No formal case, whiteboard, hidden provenance, credentials, or prepared official answer is included.

## Own prior work reused selectively

The read-only inventory ideas (relative-path file inventory, SHA-256, strict decoding profiles, recursive output-contract discovery, review-required plan template) were informed by the author's own prior local Skill:

`题目/2026-12学术效率-数据分析-科研多步骤数据分析Skill/outputs/v5/submission/scripts/discover.py`

Only applicable discovery ideas were reimplemented for this cleaning task. Statistical analysis, plotting, SQL, plan repair loops, and other unrelated functions were not copied. No repository commit is claimed because none was confirmed. No content from the separate `my-academic-skills` repository was copied.

## Open-source design references

The following projects and pinned documentation were read for design comparison. No source code or assets from them are bundled.

- pandas 2.2.3, BSD 3-Clause:
  - Project/release: https://github.com/pandas-dev/pandas/releases/tag/v2.2.3
  - License: https://github.com/pandas-dev/pandas/blob/v2.2.3/LICENSE
  - Duplicate semantics: https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.DataFrame.duplicated.html
  - Numeric conversion/precision caveat: https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.to_numeric.html
  - Ideas used: explicit duplicate subsets and keep semantics; explicit awareness of numeric precision. This implementation uses Python Decimal instead of pandas.
- OpenRefine 3.8.7, BSD 3-Clause:
  - Project/release: https://github.com/OpenRefine/OpenRefine/releases/tag/3.8.7
  - License: https://github.com/OpenRefine/OpenRefine/blob/3.8.7/LICENSE.txt
  - Clustering limits: https://openrefine.org/docs/technical-reference/clustering-in-depth
  - Facets: https://openrefine.org/docs/manual/facets
  - Ideas used: candidate inspection and human review; syntactic similarity is not semantic identity. No fuzzy clustering is executed here.

Version tags above are confirmed references; unconfirmed commit identifiers are intentionally omitted. All runtime code uses only the Python standard library. The submission itself is MIT licensed; see `LICENSE`.
