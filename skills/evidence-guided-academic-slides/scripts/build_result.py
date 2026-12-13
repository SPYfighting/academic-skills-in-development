#!/usr/bin/env python3
"""Assemble the case-compliant result.json for a paper-to-PPT run."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from contract import field_value, get_case_id, get_output_contract, load_json, result_field_specs, write_json

AUTHORITATIVE = {"case_id", "status", "outputs", "sources", "limitations", "uncertainties", "presentation",
                 "evidence_map", "render_report", "changes", "visual_review", "versions", "edit_report", "paper_coverage"}


def parse_overrides(items):
    out = {}
    for item in items:
        key, separator, raw = item.partition("=")
        if not separator or not key:
            raise ValueError("--field must be KEY=JSON_VALUE")
        try:
            out[key] = json.loads(raw)
        except json.JSONDecodeError:
            out[key] = raw
    return out


def set_dotted(data, key, value):
    parts = key.split(".")
    if any(not part for part in parts):
        return False, "empty dotted path component"
    current = data
    for part in parts[:-1]:
        if part in current:
            if not isinstance(current[part], dict):
                return False, f"conflict at non-dict path {part}"
        else:
            current[part] = {}
        current = current[part]
    leaf = parts[-1]
    if leaf in current and current[leaf] != value:
        return False, f"conflict at existing field {key}"
    current[leaf] = value
    return True, None


def type_matches(value, type_name):
    if not type_name:
        return True
    checks = {"string": lambda item: isinstance(item, str), "str": lambda item: isinstance(item, str),
              "integer": lambda item: isinstance(item, int) and not isinstance(item, bool),
              "number": lambda item: isinstance(item, (int, float)) and not isinstance(item, bool),
              "boolean": lambda item: isinstance(item, bool), "bool": lambda item: isinstance(item, bool),
              "array": lambda item: isinstance(item, list), "list": lambda item: isinstance(item, list),
              "object": lambda item: isinstance(item, dict), "dict": lambda item: isinstance(item, dict)}
    return checks.get(str(type_name).lower(), lambda item: True)(value)


def automated_visual_review(build, render, expected_pages):
    previews = {item.get("page"): item for item in render.get("previews", []) if isinstance(item, dict)}
    text_fit = build.get("text_fit_by_page", [])
    records = []
    for page in range(1, expected_pages + 1):
        fit_ok = bool(text_fit[page - 1]) if page - 1 < len(text_fit) else False
        overflow = "passed" if fit_ok else "unverified"
        clip = "passed" if fit_ok and previews.get(page, {}).get("nonblank") else "unverified"
        font = "passed" if build.get("typography_ok") else "unverified"
        template = "passed" if build.get("template_compliance") == "passed" else "partial"
        status = "passed" if overflow == clip == font == template == "passed" else "unverified"
        records.append({"page": page, "reviewer": "automated-build-render-review", "overflow": overflow,
                        "clip": clip, "font": font, "template": template, "status": status})
    overall = "passed" if records and all(item["status"] == "passed" for item in records) else "unverified"
    return {"reviewer": "automated-build-render-review", "status": overall, "pages": records,
            "notes": "Automated conservative text-fit, nonblank render, typography, and template checks; not a human visual/scientific review."}


def artifact_errors(output_dir, build, render, expected_pages):
    """Only editable/core artifacts determine failed; rendering determines partial."""
    errors = []
    for name in ("presentation.pptx", "evidence_index.json", "evidence_map.json",
                 "changes.json", "versions.json", "deck_build_report.json", "plan_validation.json"):
        path = output_dir / name
        if not path.is_file() or path.stat().st_size == 0:
            errors.append("required core artifact missing or empty: " + name)
    if int(build.get("slide_count", -1)) != expected_pages or expected_pages < 1:
        errors.append(f"build slide_count {build.get('slide_count')} does not match expected {expected_pages}")
    return errors


def render_limitations(output_dir, render, expected_pages):
    issues = []
    if not render.get("ok") or render.get("status") != "passed":
        reason = render.get("error") or "; ".join(str(item) for item in render.get("errors", [])) or "rendering was not completed or verified"
        details = [str(reason)]
        for key in ("stderr", "stdout"):
            text = str(render.get(key, "") or "").strip()
            if text and text not in details:
                details.append(text[-2000:])
        issues.append("render: " + " | ".join(details))
        return issues
    pdf_path = output_dir / str(render.get("pdf", "presentation.pdf"))
    if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        issues.append("render PDF missing or empty: " + pdf_path.name)
    if int(render.get("page_count", -1)) != expected_pages:
        issues.append(f"render page_count {render.get('page_count')} does not match expected {expected_pages}")
    previews = render.get("previews", [])
    pages = [item.get("page") for item in previews if isinstance(item, dict)]
    if sorted(pages) != list(range(1, expected_pages + 1)):
        issues.append(f"render preview pages {pages} do not match 1..{expected_pages}")
    for item in previews:
        if not isinstance(item, dict):
            continue
        preview = output_dir / str(item.get("file", ""))
        if not preview.is_file() or preview.stat().st_size == 0 or not item.get("nonblank"):
            issues.append("render preview missing, empty, or blank: " + str(item.get("file")))
    return issues


def actual_outputs(output_dir):
    names = ["presentation.pptx", "presentation.pdf", "evidence_index.json", "figure_manifest.json", "evidence_map.json", "evidence_map.md",
             "changes.json", "versions.json", "edit_report.json", "deck_build_report.json", "plan_validation.json",
             "paper_coverage.json", "paper_coverage.md", "render_report.json", "visual_review.json", "result.json"]
    names.extend(path.name for path in sorted(output_dir.glob("slide-*.png")))
    return [name for name in names if (output_dir / name).is_file() and (output_dir / name).stat().st_size > 0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--field", action="append", default=[])
    parser.add_argument("--limitation", action="append", default=[])
    args = parser.parse_args(argv)
    output_dir = Path(args.output_dir)
    try:
        case = load_json(args.case)
        build = load_json(output_dir / "deck_build_report.json") if (output_dir / "deck_build_report.json").is_file() else {"ok": False, "errors": ["deck_build_report.json missing"]}
        render = load_json(output_dir / "render_report.json") if (output_dir / "render_report.json").is_file() else {"ok": False, "status": "missing", "previews": []}
        plan_report = load_json(output_dir / "plan_validation.json") if (output_dir / "plan_validation.json").is_file() else {"ok": False, "errors": ["plan_validation.json missing"]}
        edit_report = load_json(output_dir / "edit_report.json") if (output_dir / "edit_report.json").is_file() else None
        expected_pages = int(build.get("expected_slide_count", build.get("slide_count", 0)) or 0)
        visual_review = automated_visual_review(build, render, expected_pages)
        write_json(output_dir / "visual_review.json", visual_review)
        limitations = list(args.limitation)
        for report, label in ((build, "build"), (render, "render"), (plan_report, "plan")):
            limitations.extend(f"{label}: {item}" for item in report.get("errors", []))
            limitations.extend(f"{label} warning: {item}" for item in report.get("warnings", []) if isinstance(item, dict) and item.get("type") != "template_rebuild")
        if edit_report is not None and not edit_report.get("ok"):
            limitations.extend(f"edit: {item}" for item in edit_report.get("errors", ["local edit failed"]))
        if build.get("template_compliance") == "partial":
            limitations.append("Template compliance is partial: one or more placeholder/typography fallbacks were recorded.")
        if not build.get("typography_ok", False):
            limitations.append("Typography comparison failed or was not completed.")
        if not build.get("shape_bounds_ok", False):
            limitations.append("Shape-bound check failed or was not completed.")
        if visual_review.get("status") != "passed":
            limitations.append("Per-page automated visual review is partial or unverified; human visual inspection is still required.")
        core_errors = artifact_errors(output_dir, build, render, expected_pages)
        limitations.extend(core_errors)
        render_issues = render_limitations(output_dir, render, expected_pages)
        limitations.extend(render_issues)
        edit_ok = edit_report is None or bool(edit_report.get("ok") and edit_report.get("evidence_preserved") and edit_report.get("non_target_unchanged"))
        core_ok = bool(build.get("ok") and plan_report.get("ok") and edit_ok and not core_errors)
        render_ok = bool(render.get("ok") and render.get("status") == "passed" and not render_issues)
        status = "success" if core_ok and render_ok and not limitations else ("failed" if not core_ok else "partial")
        result = {
            "case_id": get_case_id(case), "status": status,
            "presentation": "presentation.pptx", "outputs": [],
            "evidence_map": "evidence_map.json", "render_report": "render_report.json", "changes": "changes.json",
            "sources": "evidence_index.json", "visual_review": "visual_review.json", "versions": "versions.json",
            "limitations": limitations, "uncertainties": limitations,
        }
        if (output_dir / "paper_coverage.json").is_file():
            result["paper_coverage"] = "paper_coverage.json"
        else:
            limitations.append("paper coverage checklist is unavailable; this warning does not invalidate the core PPTX")
        if edit_report is not None:
            result["edit_report"] = "edit_report.json"
        overrides = parse_overrides(args.field)
        for key in overrides:
            if key.split(".")[0] in AUTHORITATIVE:
                limitations.append(f"Override ignored for authoritative field: {key}")
        specs = result_field_specs(get_output_contract(case))
        missing = []
        for field, spec in specs.items():
            required = spec.get("required", True)
            value, present = field_value(result, field)
            if present and (value is not None or not required):
                if value is not None and not type_matches(value, spec.get("type")):
                    limitations.append(f"Field {field} does not match required type {spec.get('type')}")
                continue
            if field in overrides and field.split(".")[0] not in AUTHORITATIVE:
                ok, conflict = set_dotted(result, field, overrides[field])
                if not ok:
                    limitations.append(f"Could not set field {field}: {conflict}")
                elif not type_matches(overrides[field], spec.get("type")):
                    limitations.append(f"Field {field} does not match required type {spec.get('type')}")
                continue
            if spec.get("default") is not None:
                ok, conflict = set_dotted(result, field, spec.get("default"))
                if not ok:
                    limitations.append(f"Could not set default for {field}: {conflict}")
                continue
            set_dotted(result, field, None)
            if required:
                missing.append(field)
        for key, value in overrides.items():
            if key.split(".")[0] in AUTHORITATIVE:
                continue
            ok, conflict = set_dotted(result, key, value)
            if not ok:
                limitations.append(f"Could not set override {key}: {conflict}")
        if missing:
            limitations.append("Mandatory result fields could not be filled and were set to null: " + ", ".join(missing))
        if limitations and status == "success":
            status = "partial"
        if not core_ok:
            status = "failed"
        result["status"] = status
        result["limitations"] = limitations
        result["uncertainties"] = limitations
        write_json(output_dir / "result.json", result)
        result["outputs"] = actual_outputs(output_dir)
        write_json(output_dir / "result.json", result)
        print(json.dumps({"ok": True, "status": result["status"], "missing_fields": missing,
                          "result": str(output_dir / "result.json")}, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        report = {"ok": False, "errors": [error]}
        try:
            write_json(output_dir / "result_build_report.json", report)
            write_json(output_dir / "result.json", {"case_id": "unknown-case", "status": "failed", "outputs": [], "errors": [error], "limitations": [error], "uncertainties": [error]})
        except Exception:
            pass
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
