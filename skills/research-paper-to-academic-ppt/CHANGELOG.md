# Changelog

## 1.1.0 — degraded-delivery v2

- Anchored Skill invocation to `/skills/weekly-skill` with `/app/submission` fallback.
- Preserved editable PPTX/evidence/result delivery when rendering is unavailable, fails, or times out; render success is never inferred from exit code.
- Distinguished core-artifact failure from render/template partial states and added authoritative `uncertainties`.
- Kept evidence-first content, template-native building, and placeholder fallback algorithms unchanged.
- Validated by 15/15 synthetic tests; no official score or hidden-case result is claimed.

## 1.0.0 — local v1 baseline

- Added actual-PDF evidence indexing.
- Added evidence-first page-contract validation.
- Added template-native editable PPTX generation and speaker notes.
- Added LibreOffice PDF and PyMuPDF PNG rendering.
- Added dynamic result assembly and text-package QA.
- Added synthetic paper/template/plan generators.
- No official case or platform score is claimed.
