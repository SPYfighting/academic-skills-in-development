# NOTICE

This package is a derivative implementation of the public MIT-licensed skeleton:

- Project: `research-paper-to-academic-ppt`
- Repository: https://github.com/SPYfighting/academic-skills-in-development
- Tag: `research-paper-to-academic-ppt-v1.1.0`
- Commit: `a20056444cba5363f574bd3cc9f4a841b31cee93`
- License: MIT; the license and copyright notice are retained in `LICENSE`.

Reused skeleton areas: actual-PDF discovery, dynamic output-contract helpers, editable `python-pptx` template/starting-deck handling, LibreOffice/PyMuPDF rendering, dynamic result assembly, text-package limits, and synthetic example structure.

Modified/added areas for `evidence-guided-academic-slides-v1.0.0`: `SKILL.md`, documentation, example identifiers/plan, `scripts/deck_plan.py` (expanded page cards and number/figure/causal gates), `scripts/build_deck.py` (expanded cards and versions), new `scripts/edit_deck.py` (local evidence-preserving edit and semantic locality), `scripts/render_deck.py` (actual command/hashes/pixel measurements), `scripts/build_result.py` (version/edit/core status integration), and new shared `scripts/preflight.py`. No chart-redrawing or template-reconstruction algorithm was added.

Additional modified/added areas for `evidence-guided-academic-slides-v1.2.0`: new `scripts/paper_coverage.py` (non-blocking four-section source/slide/evidence checklist), coverage-only wiring in `deck_plan.py`, `build_deck.py`, `edit_deck.py`, and `build_result.py`, plus documentation and synthetic plan declarations. The v1 claim gate, figure-byte binding, template/render implementation, and local-edit algorithms are retained; no v2 coverage hard gate is included.

API/license references:

- python-pptx: https://github.com/scanny/python-pptx (MIT), API reference only.
- pdfplumber: https://github.com/jsvine/pdfplumber (MIT), public API calls.
- PyMuPDF: https://github.com/pymupdf/PyMuPDF (AGPL/commercial); used as an installed runtime dependency, no source copied.
- Pillow: https://github.com/python-pillow/Pillow (HPND), public API calls.
- LibreOffice: https://www.libreoffice.org/ (MPL-2.0), external renderer, no source copied.
- Matplotlib: https://matplotlib.org/ (Matplotlib License), synthetic fixture generation only.

No third-party source code or formal case output is redistributed here. Third-party names remain their owners' property.
