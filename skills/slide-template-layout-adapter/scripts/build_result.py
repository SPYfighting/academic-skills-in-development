#!/usr/bin/env python3
"""Assemble dynamic case result; core failures are failed and render/gaps are partial."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from contract import (field_value, get_case_id, get_output_contract, load_json, result_field_specs,
                      set_dotted, write_json)

AUTHORITATIVE = {"case_id", "status", "outputs", "sources", "limitations", "uncertainties", "presentation",
                 "adaptation_map", "render_report", "changes", "visual_review", "source_manifest"}
CORE = ("presentation.pptx", "adaptation_map.json", "adaptation_report.json", "source_manifest.json",
        "template_inventory.json", "changes.json")


def parse_overrides(items):
    result = {}
    for item in items:
        key, separator, raw = item.partition("=")
        if not separator or not key:
            raise ValueError("--field must be KEY=JSON_VALUE")
        try:
            result[key] = json.loads(raw)
        except json.JSONDecodeError:
            result[key] = raw
    return result


def type_matches(value, type_name):
    if not type_name or value is None:
        return True
    checks = {"string": lambda x: isinstance(x, str), "str": lambda x: isinstance(x, str),
              "integer": lambda x: isinstance(x, int) and not isinstance(x, bool),
              "number": lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
              "boolean": lambda x: isinstance(x, bool), "bool": lambda x: isinstance(x, bool),
              "array": lambda x: isinstance(x, list), "list": lambda x: isinstance(x, list),
              "object": lambda x: isinstance(x, dict), "dict": lambda x: isinstance(x, dict)}
    return checks.get(str(type_name).lower(), lambda x: True)(value)


def read_report(output_dir, name, default):
    path = output_dir / name
    return load_json(path) if path.is_file() else default


def automated_review(build, render, pages):
    chains = {row["page"]: row.get("ok") for row in build.get("chain_checks", [])}
    contents = {row["page"]: row.get("ok") for row in build.get("content_checks", [])}
    previews = {row.get("page"): row for row in render.get("previews", []) if isinstance(row, dict)}
    aspects = {row.get("page"): row.get("ok") for row in build.get("aspect_ratio_checks", []) if isinstance(row, dict)}
    theme_pages = {}
    for row in build.get("theme_normalization_checks", []):
        if isinstance(row, dict):
            theme_pages[row.get("page")] = theme_pages.get(row.get("page"), True) and bool(row.get("ok"))
    records = []
    for page in range(1, pages + 1):
        checks = {"inheritance_chain": bool(chains.get(page)), "scientific_content": bool(contents.get(page)),
                  "native_image_aspect_ratio": bool(aspects.get(page, True)),
                  "theme_font_color_normalization": bool(theme_pages.get(page, True)),
                  "render_nonblank": bool(previews.get(page, {}).get("nonblank"))}
        records.append({"page": page, "checks": checks, "status": "passed_automated" if all(checks.values()) else "unverified"})
    return {"schema_version": "slide-automated-review/v1",
            "status": "passed_automated" if records and all(r["status"] == "passed_automated" for r in records) else "unverified",
            "human_visual_review": "not_performed_by_script", "pages": records,
            "scope": "Structure, exact text/notes/image preservation, and nonblank rendering; not scientific or aesthetic certification."}


def actual_outputs(output_dir):
    preferred = ["presentation.pptx", "presentation.pdf", "adaptation_map.json", "adaptation_report.json",
                 "source_manifest.json", "template_inventory.json", "changes.json", "render_report.json",
                 "visual_review.json", "result.json"]
    names = [name for name in preferred if (output_dir / name).is_file() and (output_dir / name).stat().st_size > 0]
    names += [path.name for path in sorted(output_dir.glob("slide-*.png")) if path.stat().st_size > 0]
    return names


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--field", action="append", default=[], help="truthful KEY=JSON_VALUE for an unknown dynamic field")
    parser.add_argument("--limitation", action="append", default=[])
    args = parser.parse_args(argv)
    output_dir = Path(args.output_dir).resolve()
    try:
        case = load_json(args.case)
        build = read_report(output_dir, "adaptation_report.json", {"ok": False, "errors": ["adaptation_report.json missing"]})
        render = read_report(output_dir, "render_report.json", {"ok": False, "status": "missing", "error": "render_report.json missing"})
        mapping = read_report(output_dir, "adaptation_map.json", {})
        pages = int(build.get("expected_slide_count", build.get("slide_count", 0)) or 0)
        visual = automated_review(build, render, pages)
        write_json(output_dir / "visual_review.json", visual)
        issues = list(args.limitation)
        core_errors = ["required core artifact missing or empty: " + name for name in CORE
                       if not (output_dir / name).is_file() or (output_dir / name).stat().st_size == 0]
        issues.extend(core_errors)
        for key, label in (("inheritance_chain_ok", "inheritance chain"), ("placeholder_map_ok", "placeholder idx/type map"),
                           ("theme_normalization_ok", "target theme font/color normalization"),
                           ("scientific_content_unchanged", "scientific content"), ("shape_bounds_ok", "shape bounds"),
                           ("aspect_ratio_ok", "native image aspect ratio")):
            if not build.get(key, False):
                issues.append(label + " check failed or was not completed")
        if pages < 1 or int(build.get("slide_count", -1)) != pages:
            issues.append("full-deck page count failed")
        issues.extend("adaptation: " + str(item) for item in build.get("errors", []))
        for warning in build.get("warnings", []):
            issues.append("adaptation warning: " + json.dumps(warning, ensure_ascii=False))
        render_issues = []
        if not render.get("ok") or render.get("status") != "passed":
            render_issues.append("render: " + str(render.get("error") or "rendering was not completed or verified"))
            for key in ("stderr", "stdout"):
                if render.get(key):
                    render_issues.append(f"render {key}: {str(render[key])[-2000:]}")
        pdf = output_dir / str(render.get("pdf", "presentation.pdf"))
        if not pdf.is_file() or pdf.stat().st_size == 0:
            render_issues.append("render PDF missing or empty")
        if int(render.get("page_count", -1)) != pages:
            render_issues.append(f"render page_count {render.get('page_count')} does not match {pages}")
        preview_pages = sorted(item.get("page") for item in render.get("previews", []) if isinstance(item, dict))
        if preview_pages != list(range(1, pages + 1)):
            render_issues.append("render previews do not cover every slide")
        for item in render.get("previews", []):
            preview = output_dir / str(item.get("file", ""))
            if not preview.is_file() or preview.stat().st_size == 0 or not item.get("nonblank"):
                render_issues.append("render preview missing/blank: " + str(item.get("file")))
        issues.extend(render_issues)
        adaptation_limitations = ["adaptation limitation: " + str(item) for item in build.get("limitations", [])]
        core_ok = bool(build.get("ok") and not core_errors and pages > 0 and
                       all(build.get(key, False) for key in ("inheritance_chain_ok", "placeholder_map_ok",
                                                             "theme_normalization_ok", "scientific_content_unchanged",
                                                             "shape_bounds_ok", "aspect_ratio_ok")))
        result = {"case_id": get_case_id(case), "status": "failed", "presentation": "presentation.pptx",
                  "editable_presentation": "presentation.pptx", "pdf": "presentation.pdf" if render.get("ok") else None,
                  "previews": [item.get("file") for item in render.get("previews", [])], "outputs": [],
                  "adaptation_map": "adaptation_map.json", "adaptation_report": "adaptation_report.json",
                  "source_manifest": "source_manifest.json", "template_inventory": "template_inventory.json",
                  "render_report": "render_report.json", "changes": "changes.json", "visual_review": "visual_review.json",
                  "slide_count": pages, "version": "v1.2.0", "tag": "slide-template-layout-adapter-v1.2.0",
                  "sources": [{"role": "source_deck", "path": mapping.get("source_deck"), "sha256": mapping.get("source_sha256")},
                              {"role": "target_template", "path": mapping.get("target_template"), "sha256": mapping.get("template_sha256")}],
                  "limitations": issues, "uncertainties": issues,
                  "qa_scope": "Automated structural/content/render checks only; no official-case or scientific-quality claim."}
        overrides = parse_overrides(args.field)
        for key in overrides:
            if key.split(".")[0] in AUTHORITATIVE:
                issues.append("override ignored for authoritative field: " + key)
        missing = []
        for field, spec in result_field_specs(get_output_contract(case)).items():
            value, present = field_value(result, field)
            if present and value is not None:
                if not type_matches(value, spec.get("type")):
                    issues.append(f"field {field} does not match required type {spec.get('type')}")
                continue
            if field in overrides and field.split(".")[0] not in AUTHORITATIVE:
                ok, error = set_dotted(result, field, overrides[field])
                if not ok:
                    issues.append(f"could not set field {field}: {error}")
                value = overrides[field]
                if spec.get("required", True) and not type_matches(value, spec.get("type")):
                    issues.append(f"override {field} does not match type {spec.get('type')}")
                continue
            if spec.get("default") is not None:
                ok, error = set_dotted(result, field, spec["default"])
                if not ok:
                    issues.append(f"could not set default {field}: {error}")
                continue
            set_dotted(result, field, None)
            if spec.get("required", True):
                missing.append(field)
        for key, value in overrides.items():
            if key.split(".")[0] not in AUTHORITATIVE:
                ok, error = set_dotted(result, key, value)
                if not ok:
                    issues.append(f"could not set override {key}: {error}")
        if missing:
            issues.append("mandatory dynamic result fields set to null pending truthful values: " + ", ".join(missing))
        result["status"] = "failed" if not core_ok else "partial" if issues or missing else "success"
        result["limitations"], result["uncertainties"] = issues + adaptation_limitations, issues + adaptation_limitations
        write_json(output_dir / "result.json", result)
        result["outputs"] = actual_outputs(output_dir)
        write_json(output_dir / "result.json", result)
        print(json.dumps({"ok": True, "status": result["status"], "missing_fields": missing,
                          "result": str(output_dir / "result.json")}, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        write_json(output_dir / "result.json", {"case_id": "unknown-case", "status": "failed", "outputs": [],
                                                 "limitations": [error], "uncertainties": [error]})
        print(json.dumps({"ok": False, "error": error}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
