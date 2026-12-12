#!/usr/bin/env python3
"""Run the evidence-first chart parsing workflow."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from chart_core import ChartError, extract_bars, extract_measurements, extract_xy, load_image, write_overlays
from discover import discover_case
from result_core import build_result, validate_result
from table_core import read_table, write_csv


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def safe_table_id(value, fallback="table"):
    value = str(value or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value) or ".." in value:
        raise ChartError("unsafe table id: %r" % value)
    return value


def template_plan(profile):
    tables = []
    for index, item in enumerate(profile.get("tables", []), 1):
        try:
            table_id = safe_table_id(Path(item["path"]).stem, "table-%d" % index)
        except ChartError:
            table_id = "table-%d" % index
        tables.append({"id": table_id, "source": item["path"], "role": "raw_table"})
    return {
        "case_id": profile.get("case_id"),
        "summary": "Template only; the Agent must inspect actual materials and replace this plan.",
        "charts": [],
        "tables": tables,
        "contract_values": {},
        "uncertainties": ["chart_plan.json was not supplied; no chart values were invented"],
    }


def _load_plan(plan_path, profile):
    if not plan_path.exists():
        return template_plan(profile), False, None
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        if not isinstance(plan, dict):
            raise ValueError("chart plan must be a JSON object")
        return plan, True, None
    except Exception as exc:
        return template_plan(profile), True, "%s: %s" % (type(exc).__name__, exc)


def _resolve_input_file(input_dir, source):
    if not isinstance(source, str) or not source.strip():
        raise ChartError("source path is missing")
    relative = Path(source)
    if relative.is_absolute():
        raise ChartError("absolute source paths are not allowed: %s" % source)
    root = input_dir.resolve()
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ChartError("source escapes input root: %s" % source) from exc
    current = root
    for part in candidate.relative_to(root).parts:
        current = current / part
        if current.is_symlink():
            raise ChartError("symbolic-link source is not allowed: %s" % source)
    if not candidate.is_file():
        raise ChartError("source is not a regular file: %s" % source)
    return candidate


def _unique_chart_ids(charts):
    counts = {}
    for index, chart in enumerate(charts, 1):
        original = chart.get("id") or "chart-%d" % index
        counts[original] = counts.get(original, 0) + 1
    used = set()
    conflicts = []
    for index, chart in enumerate(charts, 1):
        original = chart.get("id") or "chart-%d" % index
        chart["source_id"] = original
        if counts[original] == 1:
            chart["id"] = original
        else:
            base = "%s@%s" % (original, chart.get("panel") or "chart")
            candidate = base
            suffix = 2
            while candidate in used:
                candidate = "%s#%d" % (base, suffix)
                suffix += 1
            chart["id"] = candidate
            chart["id_conflict"] = True
            chart["conflict_group"] = original
            conflicts.append("duplicate chart id %s; internal id %s" % (original, candidate))
        used.add(chart["id"])
    return conflicts


def _validate_chart_evidence(chart, input_dir, profile):
    evidence = chart.get("evidence", {})
    issues = []
    if not isinstance(evidence, dict) or not evidence:
        return {"resolved": False, "issues": ["chart evidence is missing"]}
    try:
        if int(evidence.get("page")) <= 0:
            raise ValueError
    except (TypeError, ValueError):
        issues.append("page must be a positive integer")
    figure = evidence.get("figure")
    if not isinstance(figure, str) or not figure.strip():
        issues.append("figure label is missing")
    if chart.get("panel") and evidence.get("panel") and chart.get("panel") != evidence.get("panel"):
        issues.append("evidence panel does not match chart panel")
    corpus_parts = []
    task_path = input_dir / "task.md"
    if task_path.exists():
        corpus_parts.append(task_path.read_text(encoding="utf-8", errors="replace"))
    for item in profile.get("files", []):
        if Path(item["path"]).suffix.lower() in (".md", ".txt", ".xml", ".json", ".csv", ".tsv"):
            try:
                corpus_parts.append((input_dir / item["path"]).read_text(encoding="utf-8", errors="replace"))
            except Exception:
                pass
    corpus = "\n".join(corpus_parts)
    figure_refs = re.findall(r"Figure\s+\d+", corpus, flags=re.IGNORECASE)
    if figure_refs and figure and figure not in corpus:
        issues.append("figure label not found in task/caption/input index")
    return {"resolved": not issues, "issues": issues, "method": "task_caption_or_agent_declared_figure_with_matching_panel"}


def _unique_table_ids(tables):
    counts = {}
    for index, table in enumerate(tables, 1):
        original = table.get("id") or "table-%d" % index
        counts[original] = counts.get(original, 0) + 1
    used = set()
    conflicts = []
    for index, table in enumerate(tables, 1):
        original = table.get("id") or "table-%d" % index
        table["source_id"] = original
        if counts[original] == 1:
            table["id"] = original
        else:
            candidate = original
            suffix = 2
            while candidate in used:
                candidate = "%s__%d" % (original, suffix)
                suffix += 1
            table["id"] = candidate
            table["id_conflict"] = True
            table["conflict_group"] = original
            conflicts.append("duplicate table id %s; internal id %s" % (original, candidate))
        used.add(table["id"])
    return conflicts


def run(input_dir, output_dir, work_dir, plan_path=None):
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    work_dir = Path(work_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    profile = discover_case(input_dir)
    write_json(work_dir / "case_profile.json", profile)
    plan_path = Path(plan_path) if plan_path else work_dir / "chart_plan.json"
    plan, plan_supplied, plan_error = _load_plan(plan_path, profile)
    if not plan_supplied:
        write_json(work_dir / "chart_plan.template.json", plan)
    case_id = profile.get("case_id")
    errors = []
    uncertainties = list(plan.get("uncertainties", []))
    qa_checks = []
    if plan_error:
        errors.append("chart_plan.json could not be read: %s" % plan_error)
        qa_checks.append({"name": "plan_present", "status": "failed", "detail": plan_error})
    elif not plan_supplied:
        errors.append("chart_plan.json missing")
        qa_checks.append({"name": "plan_present", "status": "failed", "detail": "Agent must create chart_plan.json from real materials"})
    else:
        qa_checks.append({"name": "plan_present", "status": "passed", "detail": "chart_plan.json loaded"})
    if plan.get("case_id") and plan.get("case_id") != case_id:
        errors.append("plan case_id %r does not match authoritative case_id %r" % (plan.get("case_id"), case_id))
        uncertainties.append("plan case_id mismatch; authoritative case.json value was retained")
        qa_checks.append({"name": "case_id_authority", "status": "failed", "detail": "plan case_id mismatch"})
    else:
        qa_checks.append({"name": "case_id_authority", "status": "passed", "detail": "case_id from case.json/profile"})
    charts = plan.get("charts", [])
    if not isinstance(charts, list):
        charts = []
        errors.append("charts must be a list")
    valid_charts = []
    for index, chart in enumerate(charts):
        if not isinstance(chart, dict):
            message = "charts[%d] must be an object" % index
            errors.append(message)
            uncertainties.append(message)
            continue
        valid_charts.append(chart)
    charts = valid_charts
    chart_conflicts = _unique_chart_ids(charts)
    for message in chart_conflicts:
        errors.append(message)
        uncertainties.append(message)
    chart_results = []
    table_results = []
    artifacts = {"charts_json": "charts.json", "tables_json": "tables.json", "evidence_json": "evidence.json", "qa_json": "qa.json", "result_json": "result.json", "overlays": {}}
    all_points = []
    for chart in charts:
        chart_id = chart.get("id", "chart")
        try:
            source = _resolve_input_file(input_dir, chart.get("source"))
            width, height, rgb = load_image(source)
            kind = chart.get("kind", "xy")
            if kind in ("xy", "xy_line", "xy_scatter"):
                result = extract_xy(chart, width, height, rgb)
            elif kind == "bar":
                result = extract_bars(chart, width, height, rgb)
            elif kind == "microscopy":
                result = extract_measurements(chart, width, height, rgb)
            else:
                raise ChartError("unsupported chart kind: %s" % kind)
            evidence_validation = _validate_chart_evidence(chart, input_dir, profile)
            result["evidence_validation"] = evidence_validation
            if not evidence_validation["resolved"]:
                errors.append("%s evidence invalid: %s" % (chart_id, "; ".join(evidence_validation["issues"])))
                uncertainties.append("%s evidence could not be verified" % chart_id)
            qa_checks.append({"name": "%s_evidence" % chart_id, "status": "passed" if evidence_validation["resolved"] else "failed", "detail": "; ".join(evidence_validation["issues"]) if evidence_validation["issues"] else "evidence location accepted"})
            overlays = write_overlays(result, source, output_dir)
            result["overlays"] = overlays
            artifacts["overlays"][chart_id] = overlays
            chart_results.append(result)
            all_points.extend(result.get("points", []))
            if result.get("kind") in ("xy", "xy_line", "xy_scatter"):
                if not result.get("points"):
                    uncertainties.append("%s: no data pixels detected inside the declared ROI" % chart_id)
                for axis_name in ("x_axis", "y_axis"):
                    if not result[axis_name].get("unit"):
                        uncertainties.append("%s: %s unit is not declared" % (chart_id, axis_name))
                ambiguous = [s for s in result.get("series", []) if s.get("ambiguous_columns", 0) > 0]
                for series in ambiguous:
                    uncertainties.append("%s/%s: %d ambiguous columns; candidate segments are recorded in charts.json" % (chart_id, series.get("name"), series.get("ambiguous_columns", 0)))
                qa_checks.append({"name": "%s_calibration" % chart_id, "status": "passed" if result["x_axis"]["max_residual"] < 1e-6 and result["y_axis"]["max_residual"] < 1e-6 else "failed", "detail": "calibration residuals recorded in charts.json"})
                qa_checks.append({"name": "%s_points" % chart_id, "status": "passed" if result.get("points") else "failed", "detail": "%d extracted points" % len(result.get("points", []))})
                qa_checks.append({"name": "%s_unambiguous" % chart_id, "status": "passed" if not ambiguous else "failed", "detail": "%d series with ambiguous columns" % len(ambiguous)})
            elif result.get("kind") == "bar":
                not_detected = [b for b in result.get("bars", []) if b.get("status") == "not_detected"]
                for bar in not_detected:
                    uncertainties.append("%s: bar %s was not detected; no value invented" % (chart_id, bar.get("name")))
                unverified_errors = [b for b in result.get("bars", []) if b.get("error_bar", {}).get("status") == "unverified"]
                for bar in unverified_errors:
                    uncertainties.append("%s: bar %s error bar was not verified in the image; no deterministic error value reported" % (chart_id, bar.get("name")))
                qa_checks.append({"name": "%s_bars" % chart_id, "status": "passed" if result.get("bars") and not not_detected and not unverified_errors else "failed", "detail": "%d bars, %d not detected, %d unverified error bars" % (len(result.get("bars", [])), len(not_detected), len(unverified_errors))})
            else:
                unverified_scale = result.get("scale_bar", {}).get("status") != "verified"
                unverified_measurements = [m for m in result.get("measurements", []) if m.get("status") != "verified"]
                if unverified_scale:
                    uncertainties.append("%s: scale bar was not verified in the image" % chart_id)
                for measurement in unverified_measurements:
                    uncertainties.append("%s: measurement %s was not verified; no real length reported" % (chart_id, measurement.get("name")))
                qa_checks.append({"name": "%s_measurements" % chart_id, "status": "passed" if result.get("measurements") and not unverified_scale and not unverified_measurements else "failed", "detail": "%d measurements, scale_verified=%s" % (len(result.get("measurements", [])), not unverified_scale)})
        except Exception as exc:
            errors.append("%s: %s" % (chart_id, exc))
            uncertainties.append("%s: parsing failed; no values invented (%s)" % (chart_id, exc))
    declared_tables = set()
    parsed_tables = set()
    tables = plan.get("tables", [])
    if not isinstance(tables, list):
        tables = []
        errors.append("tables must be a list")
    valid_tables = []
    for index, table in enumerate(tables):
        if not isinstance(table, dict):
            message = "tables[%d] must be an object" % index
            errors.append(message)
            uncertainties.append(message)
            continue
        valid_tables.append(table)
    tables = valid_tables
    table_conflicts = _unique_table_ids(tables)
    for message in table_conflicts:
        errors.append(message)
        uncertainties.append(message)
    for table in tables:
        table_id = table.get("id", "table")
        try:
            table_id = safe_table_id(table_id)
            source = _resolve_input_file(input_dir, table.get("source"))
            rel_source = source.relative_to(input_dir.resolve()).as_posix()
            declared_tables.add(rel_source)
            result = read_table(source, table_id, table.get("source"), table.get("role", "raw_table"))
            result["units"] = table.get("units", {})
            table_results.append(result)
            parsed_tables.add(rel_source)
            csv_path = output_dir / "tables" / (result["id"] + ".csv")
            write_csv(csv_path, result["headers"], result["rows"])
            result["csv_artifact"] = csv_path.relative_to(output_dir).as_posix()
        except Exception as exc:
            errors.append("%s: %s" % (table_id, exc))
            uncertainties.append("%s: table could not be parsed safely (%s)" % (table_id, exc))
    discovered_tables = {item["path"] for item in profile.get("tables", [])}
    for rel_source in sorted(discovered_tables - declared_tables):
        errors.append("supplied table was not declared in chart_plan.json: %s" % rel_source)
        uncertainties.append("supplied table was not parsed: %s" % rel_source)
    for rel_source in sorted(declared_tables - parsed_tables):
        if rel_source not in discovered_tables:
            continue
        errors.append("supplied table was declared but not parsed: %s" % rel_source)
    qa_checks.append({"name": "all_tables_covered", "status": "passed" if discovered_tables <= parsed_tables else "failed", "detail": "%d discovered, %d parsed" % (len(discovered_tables), len(parsed_tables))})
    if all_points:
        csv_path = output_dir / "charts.csv"
        headers = ["chart_id", "series", "x", "y", "x_unit", "y_unit", "pixel_x", "pixel_y", "method", "reading_type"]
        rows = [[p["chart_id"], p["series"], p["x"], p["y"], p["x_unit"], p["y_unit"], p["pixel"][0], p["pixel"][1], p["method"], p["reading_type"]] for p in all_points]
        write_csv(csv_path, headers, rows)
        artifacts["charts_csv"] = "charts.csv"
    result = build_result(case_id, profile, plan, chart_results, table_results, artifacts, uncertainties, qa_checks, errors)
    result["qa"]["checks"].extend(validate_result(result))
    result["qa"]["status"] = "passed" if all(c.get("status") == "passed" for c in result["qa"]["checks"]) else "failed"
    if result["qa"]["status"] != "passed" and result["status"] == "success":
        result["status"] = "partial"
    write_json(output_dir / "charts.json", chart_results)
    write_json(output_dir / "tables.json", table_results)
    write_json(output_dir / "evidence.json", result["evidence"])
    write_json(output_dir / "qa.json", result["qa"])
    write_json(output_dir / "result.json", result)
    summary = {"case_id": case_id, "status": result["status"], "charts": len(chart_results), "tables": len(table_results), "points": len(all_points), "errors": errors, "uncertainties": uncertainties, "qa": result["qa"]["status"]}
    write_json(work_dir / "run_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--plan")
    args = parser.parse_args()
    return run(args.input, args.output, args.work, args.plan)


if __name__ == "__main__":
    sys.exit(main())
