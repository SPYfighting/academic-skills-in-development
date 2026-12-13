# NOTICE

This package is original implementation work for the Bohrium Playground G04 scientific-figure label-correction task.

Method references recorded before implementation:

- Noto CJK, `notofonts/noto-cjk`, commit `f8d157532fbfaeda587e826d4cd5b21a49186f7c`, SIL OFL 1.1: font coverage/fallback concepts only. No font files or code are distributed.
- Pillow, `python-pillow/Pillow`, commit `d36d996dbafc9f668496cc3d3afc9ac74b64057a`, MIT-CMU: text measurement and rendered-artifact inspection concepts. No Pillow source code is copied. v3 optionally invokes an installed Pillow runtime for RGB/RGBA PNG rendering; `requirements-raster.txt` pins the tested version, while SVG remains standard-library-only.

The implementation uses Python standard-library string, XML, JSON, hash, SVG text, and font-cmap facilities, plus the optional Pillow runtime above. No third-party code, font file, scientific figure, translation table, or hidden-case material is included. All included SVG examples and their arbitrary label strings are synthetic inputs created for this task.

The included MIT license applies to this original package. Third-party names and links remain the property of their respective owners.
