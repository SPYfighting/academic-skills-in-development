#!/usr/bin/env python3
"""Run the research-data-visualization skill on an unknown case schema."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import platform
import shutil
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from charting import auto_plan, compute_statistics, configure_matplotlib, normalize_plan, prepare_data, render_chart
from contract import compile_contract
from discover import discover, load_table_by_id
from qa import run_qa


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def copy_code(output_dir: Path) -> None:
    src = Path(__file__).resolve().parent
    dst = output_dir / "code"
    dst.mkdir(parents=True, exist_ok=True)
    for path in src.glob("*.py"):
        shutil.copy2(path, dst / path.name)


def environment_info() -> dict:
    pkgs = {}
    for name in ("pandas", "numpy", "matplotlib", "scipy", "Pillow", "fonttools"):
        try:
            pkgs[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            pkgs[name] = None
    return {"python": platform.python_version(), "platform": platform.platform(), "packages": pkgs,
            "executable": sys.executable}


def _contract_fields(contract: Any) -> list[tuple[str, Any]]:
    if isinstance(contract, dict) and isinstance(contract.get("properties"), dict):
        return list(contract["properties"].items())
    if isinstance(contract, dict) and isinstance(contract.get("fields"), list):
        return [(x.get("name") or x.get("key") or x.get("id"), x) for x in contract["fields"] if isinstance(x, dict)]
    if isinstance(contract, dict):
        return list(contract.items())
    if isinstance(contract, list):
        return [(x if isinstance(x, str) else (x.get("name") or x.get("key") or x.get("id")), x) for x in contract]
    return []


def _lookup_result(result: dict, key: str) -> Any:
    direct = {
        "summary": result.get("summary"), "description": result.get("summary"),
        "caption": result.get("captions_md"), "captions": result.get("captions_md"),
        "status": result.get("status"), "case_id": result.get("case_id"),
        "charts": result.get("charts"), "figures": result.get("charts"),
        "results": result.get("charts"), "data": result.get("charts"),
        "statistics": result.get("statistics"), "methods": result.get("methods"),
        "cleaning": result.get("changes"), "change_records": result.get("changes"),
        "changes": result.get("changes"), "sources": result.get("sources"),
        "source": (result.get("sources") or [{}])[0].get("path") if result.get("sources") else None,
        "qa": result.get("qa"), "checks": result.get("checks"),
        "uncertainties": result.get("uncertainties"), "warnings": result.get("warnings"),
        "artifacts": result.get("artifacts"), "outputs": result.get("outputs"),
        "code": result.get("outputs", {}).get("code"), "run_log": result.get("outputs", {}).get("run_log"),
        "editable_source": result.get("outputs", {}).get("editable_source"),
        "svg": result.get("outputs", {}).get("editable_source"),
        "pdf": result.get("outputs", {}).get("pdf"),
        "png": result.get("outputs", {}).get("preview_png"),
        "preview": result.get("outputs", {}).get("preview_png"),
        "preview_png": result.get("outputs", {}).get("preview_png"),
        "chart_data": (result.get("charts") or [{}])[0].get("data") if result.get("charts") else None,
        "plot_data": (result.get("charts") or [{}])[0].get("data") if result.get("charts") else None,
        "figure_data": (result.get("charts") or [{}])[0].get("data") if result.get("charts") else None,
        "data_path": (result.get("charts") or [{}])[0].get("data") if result.get("charts") else None,
        "chart_path": result.get("outputs", {}).get("editable_source"),
        "figure_path": result.get("outputs", {}).get("editable_source"),
        "result_path": str(Path(result.get("outputs", {}).get("run_log", "")).parent / "result.json") if result.get("outputs", {}).get("run_log") else None,
        "qa_path": result.get("outputs", {}).get("qa"),
        "analysis_path": result.get("outputs", {}).get("analysis"),
        "captions_path": result.get("outputs", {}).get("captions"),
        "cleaning_rules": result.get("changes"), "statistical_results": result.get("statistics"),
        "figure_caption": result.get("captions_md"), "legend": result.get("legend"),
        "sample_sizes": result.get("sample_sizes"), "n": result.get("sample_size"),
        "units": result.get("units"), "axis_labels": result.get("axis_labels"),
        "export_formats": result.get("export_formats"), "dpi": result.get("dpi"),
        "resolution": result.get("dpi"), "editable": result.get("outputs", {}).get("editable_source"),
        "vector": result.get("outputs", {}).get("pdf"), "preview_pdf": result.get("outputs", {}).get("pdf"),
        "chart_type": (result.get("charts") or [{}])[0].get("chart_type") if result.get("charts") else None,
        "x_label": (result.get("charts") or [{}])[0].get("spec", {}).get("x_label") if result.get("charts") else None,
        "y_label": (result.get("charts") or [{}])[0].get("spec", {}).get("y_label") if result.get("charts") else None,
        "error_definition": (result.get("charts") or [{}])[0].get("statistics", {}).get("error_definition") if result.get("charts") else None,
        "significance": (result.get("charts") or [{}])[0].get("statistics", {}).get("significance") if result.get("charts") else None,
        "n_rows": (result.get("charts") or [{}])[0].get("statistics", {}).get("n_rows") if result.get("charts") else None,
        "sample_size": ((result.get("charts") or [{}])[0].get("source", {}).get("rows") or (result.get("charts") or [{}])[0].get("statistics", {}).get("n_rows")) if result.get("charts") else None,
        "chart_count": len(result.get("charts") or []), "n_charts": len(result.get("charts") or []),
        "figure_count": len(result.get("charts") or []),
    }
    if key in direct and direct[key] is not None:
        return direct[key]
    counts = result.get("counts") or {}
    if key in counts and counts[key] is not None:
        return counts[key]
    outputs = result.get("outputs") or {}
    if key in outputs:
        return outputs[key]
    if key in result and result[key] is not None:
        return result[key]
    aliases = {
        "editable": "editable_source", "source_svg": "editable_source", "svg_path": "editable_source",
        "pdf_path": "pdf", "png_path": "preview_png", "preview_image": "preview_png",
        "figure": "editable_source", "plot": "editable_source", "chart": "editable_source",
        "n": "n_rows", "n_observations": "n_rows", "row_count": "n_rows",
        "error_bar": "error_definition", "error_bars": "error_definition",
        "figure_caption": "caption", "figures": "charts", "results_json": "charts",
    }
    if key in aliases:
        return _lookup_result(result, aliases[key])
    return None


def apply_contract(result: dict, contract: Any) -> list[str]:
    missing = []
    for key, definition in _contract_fields(contract):
        if not key:
            continue
        value = _lookup_result(result, key)
        if value is None and isinstance(definition, dict) and "default" in definition:
            value = definition["default"]
        if value is None and isinstance(definition, dict):
            typ = str(definition.get("type", "")).lower()
            lk = str(key).lower()
            if typ in {"integer", "number"}:
                value = (result.get("counts") or {}).get(lk)
            if value is None and (lk.endswith("_path") or lk in {"path", "file", "artifact"}):
                base = lk[:-5] if lk.endswith("_path") else lk
                value = (result.get("outputs") or {}).get(base)
            if value is None and typ == "array":
                if any(w in lk for w in ("chart", "figure", "plot")):
                    value = result.get("charts")
                elif "source" in lk:
                    value = result.get("sources")
                elif any(w in lk for w in ("change", "clean")):
                    value = result.get("changes")
            if value is None and typ == "object":
                if lk in {"qa", "quality", "checks"}:
                    value = result.get("qa")
                elif lk in {"analysis", "methods", "statistics"}:
                    value = result.get("statistics") or result.get("methods")
        result[key] = value
        if value is None:
            missing.append(key)
    return missing


def _source_records(profile: dict, charts: list[dict]) -> list[dict]:
    used = {c.get("spec", {}).get("source_id") for c in charts}
    records = []
    for table in profile.get("tables", []):
        if table.get("id") in used or not charts:
            records.append({"id": table.get("id"), "path": table.get("path"), "table": table.get("table"),
                            "sha256": table.get("sha256"), "rows": table.get("rows"),
                            "columns": table.get("columns"), "load": table.get("load")})
    return records


def _summary(charts: list[dict], status: str) -> str:
    if not charts:
        return f"No chart could be produced from the discovered sources; status={status}."
    types = ", ".join(f"{c['id']}:{c['chart_type']}" for c in charts)
    return f"Produced {len(charts)} chart(s) ({types}) with source data, statistics, captions, editable SVG, PDF, PNG and QA; status={status}."


def run_all(input_dir: str, work_dir: str, output_dir: str) -> tuple[int, dict]:
    input_path, work_path, output_path = Path(input_dir), Path(work_dir), Path(output_dir)
    work_path.mkdir(parents=True, exist_ok=True)
    output_path.mkdir(parents=True, exist_ok=True)
    log: list[str] = []
    log.append(f"{now()} discover input={input_path}")
    profile = discover(input_path, work_path)
    log.append(f"discovered {len(profile.get('tables', []))} tables; primary={profile.get('primary_table_id')}")
    copy_code(output_path)
    write_json(output_path / "environment.json", environment_info())
    plan_path = work_path / "plan.json"
    plan_error = None
    raw_plan = None
    if plan_path.exists():
        try:
            raw_plan = read_json(plan_path)
            log.append(f"loaded plan={plan_path}")
        except Exception as exc:
            plan_error = f"{type(exc).__name__}: {exc}"
            log.append(f"plan parse error: {plan_error}")
    plan, contract_report = compile_contract(profile, raw_plan, from_agent=raw_plan is not None)
    plan_warnings = list(contract_report.get("warnings", []))
    if plan_error:
        plan_warnings.append(f"plan parse error; automatic fallback used: {plan_error}")
        contract_report.setdefault("warnings", []).append(plan_warnings[-1])
    write_json(work_path / "plan.resolved.json", plan)
    write_json(output_path / "contract_report.json", contract_report)
    write_json(output_path / "selection_rationale.json", {
        "auto_selected": plan.get("auto_selected", False),
        "selection_rule": plan.get("selection_rule", "contract-compiled plan validated against discovered schema"),
        "charts": [{"id": c.get("id"), "chart_type": c.get("chart_type"),
                    "rationale": c.get("rationale") or "validated agent plan"} for c in plan.get("charts", [])],
        "contract_complete": contract_report.get("complete"),
        "warnings": plan_warnings,
    })
    _, font_family = configure_matplotlib()
    charts: list[dict] = []
    all_changes: list[dict] = []
    uncertainties: list[str] = list(profile.get("warnings", [])) + plan_warnings
    warnings_out: list[str] = list(plan_warnings)
    artifacts: list[dict] = []
    outputs: dict[str, Any] = {"code": str(output_path / "code"), "run_log": str(output_path / "run.log"),
                               "contract_report": str(output_path / "contract_report.json")}
    result = {"case_id": profile.get("case_id"), "status": "running", "summary": "Execution started; partial results are saved incrementally.",
              "generated_at": now(), "outputs": outputs, "charts": charts, "sources": [],
              "changes": all_changes, "uncertainties": uncertainties, "warnings": warnings_out,
              "checks": [], "qa": {"status": "running"}, "artifacts": artifacts,
              "contract_report": contract_report}
    write_json(output_path / "result.json", result)
    for index, spec in enumerate(plan.get("charts", []), 1):
        cid = spec["id"]
        log.append(f"{now()} render {cid} type={spec['chart_type']} source={spec.get('source_id')}")
        try:
            df, source = load_table_by_id(profile, spec.get("source_id"))
            prepared, changes = prepare_data(df, spec)
            stats, chart_df = compute_statistics(prepared, spec)
            base = output_path / "figure" if index == 1 else output_path / "figures" / cid
            rendered = render_chart(prepared, spec, stats, chart_df, base, work_path, font_family)
            rendered["source"] = {"id": source.get("id"), "path": source.get("path"), "table": source.get("table"),
                                  "sha256": source.get("sha256"), "rows": source.get("rows")}
            rendered["changes"] = changes
            charts.append(rendered)
            all_changes.extend({"chart_id": cid, **c} for c in changes)
            uncertainties.extend(f"{cid}: {w}" for w in rendered.get("warnings", []))
            warnings_out.extend(f"{cid}: {w}" for w in rendered.get("warnings", []))
            artifacts.extend([
                {"id": f"{cid}-svg", "path": rendered["svg"], "type": "figure", "format": "svg", "chart_id": cid},
                {"id": f"{cid}-pdf", "path": rendered["pdf"], "type": "figure", "format": "pdf", "chart_id": cid},
                {"id": f"{cid}-png", "path": rendered["png"], "type": "figure", "format": "png", "chart_id": cid},
                {"id": f"{cid}-data", "path": rendered["data"], "type": "data", "format": "csv", "chart_id": cid},
                {"id": f"{cid}-summary", "path": rendered["summary"], "type": "data", "format": "json", "chart_id": cid},
            ])
            if index == 1:
                outputs.update({"editable_source": rendered["svg"], "pdf": rendered["pdf"], "preview_png": rendered["png"]})
            outputs.setdefault("figures", []).append({"id": cid, "svg": rendered["svg"], "pdf": rendered["pdf"], "png": rendered["png"]})
            log.append(f"{now()} completed {cid}: rows={stats.get('n_rows')} warnings={len(rendered.get('warnings', []))}")
        except Exception as exc:
            message = f"{cid}: {type(exc).__name__}: {exc}"
            log.append(message + "\n" + traceback.format_exc())
            uncertainties.append(message)
            warnings_out.append(message)
        result.update({"summary": _summary(charts, "partial"), "charts": charts, "sources": _source_records(profile, charts),
                       "changes": all_changes, "outputs": outputs, "artifacts": artifacts,
                       "uncertainties": uncertainties, "warnings": warnings_out})
        write_json(output_path / "result.json", result)
    captions_md = "\n\n".join(f"## {c['id']} — {c['title']}\n\n{c['caption']}" for c in charts)
    (output_path / "captions.md").write_text(captions_md + "\n", encoding="utf-8")
    write_json(output_path / "changes.json", all_changes)
    write_json(output_path / "analysis.json", {
        "case_id": profile.get("case_id"), "plan": plan, "sources": _source_records(profile, charts),
        "changes": all_changes, "charts": [{"id": c["id"], "statistics": c["statistics"],
                                            "caption": c["caption"], "rationale": c["rationale"]} for c in charts],
        "uncertainties": uncertainties, "warnings": warnings_out,
    })
    outputs.update({"captions": str(output_path / "captions.md"), "analysis": str(output_path / "analysis.json"),
                    "changes": str(output_path / "changes.json"), "qa": str(output_path / "qa.json"),
                    "selection_rationale": str(output_path / "selection_rationale.json"),
                    "environment": str(output_path / "environment.json"),
                    "contract_report": str(output_path / "contract_report.json")})
    statistics = {c["id"]: c["statistics"] for c in charts}
    methods = {
        "data_discovery": "recursive schema discovery; CSV/TSV/JSON/JSONL/Excel/SQLite read-only loading",
        "cleaning": "explicit per-chart change records; no imputation; no outlier removal unless requested",
        "chart_selection": plan.get("selection_rule", "contract-compiled data-type + task-keyword rules"),
        "contract_compiler": "task.md + case.json + discovered schema; explicit task text only, no invented units/tests",
        "error_bars": "SD, SEM, or 95% t interval only when explicitly selected; n is annotated",
        "export": "Matplotlib SVG with live text, PDF Type 42 fonts, PNG at requested DPI (default 300)",
        "palette": "Okabe-Ito colorblind-safe palette with hatches/markers/linestyles for redundant encoding",
    }
    first_spec = (charts[0].get("spec") if charts else {}) or {}
    derived_units = {axis: first_spec.get(f"unit_{axis}") or "" for axis in ("x", "y")}
    derived_axis_labels = {axis: first_spec.get(f"{axis}_label") or first_spec.get(axis) or "" for axis in ("x", "y")}
    result.update({"counts": {"charts": len(charts), "sources": len(_source_records(profile, charts)),
                              "artifacts": len(artifacts)},
                   "units": derived_units, "axis_labels": derived_axis_labels,
                   "export_formats": ["svg", "pdf", "png"], "dpi": int(first_spec.get("dpi", 300)),
                   "sample_size": ((charts[0].get("source") or {}).get("rows") if charts else None),
                   "sample_sizes": [c.get("statistics", {}).get("n_rows") for c in charts],
                   "significance": (charts[0].get("statistics", {}).get("significance") if charts else None),
                   "legend": sorted({label for c in charts for label in c.get("legend_labels", [])}),
                   "summary": _summary(charts, "partial"), "outputs": outputs, "charts": charts,
                   "sources": _source_records(profile, charts), "statistics": statistics, "methods": methods,
                   "captions_md": captions_md, "changes": all_changes, "uncertainties": uncertainties,
                   "warnings": warnings_out, "artifacts": artifacts, "contract_report": contract_report})
    missing_contract = apply_contract(result, profile.get("output_contract"))
    if missing_contract:
        uncertainties.append("output_contract fields not filled: " + ", ".join(missing_contract))
    qa = run_qa(profile, charts, output_path, result, contract_report)
    write_json(output_path / "qa.json", qa)
    result["qa"] = qa
    result["checks"] = qa["checks"]
    status = "success" if charts and not missing_contract and qa["status"] == "pass" else "partial"
    result["status"] = status
    result["summary"] = _summary(charts, status)
    result["generated_at"] = now()
    result["output_contract"] = profile.get("output_contract")
    result["result"] = {"summary": result["summary"], "status": status, "outputs": outputs,
                        "charts": [{"id": c["id"], "chart_type": c["chart_type"]} for c in charts]}
    log.append(f"{now()} qa={qa['status']} status={status} charts={len(charts)} missing_contract={missing_contract}")
    (output_path / "run.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    write_json(output_path / "result.json", result)
    write_json(work_path / "result.json", result)
    return (0 if status == "success" else 1), result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Research data visualization: discover, plan, render, export, and QA.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("discover")
    d.add_argument("--input", default="/input")
    d.add_argument("--work", default="/app/work")
    c = sub.add_parser("contract")
    c.add_argument("--input", default="/input")
    c.add_argument("--work", default="/app/work")
    a = sub.add_parser("all")
    a.add_argument("--input", default="/input")
    a.add_argument("--work", default="/app/work")
    a.add_argument("--output", default="/app/output")
    args = ap.parse_args(argv)
    if args.cmd == "discover":
        profile = discover(args.input, args.work)
        print(json.dumps({"case_id": profile.get("case_id"), "primary_table_id": profile.get("primary_table_id"),
                          "tables": [{"id": t["id"], "rows": t["rows"], "numeric": t["numeric_columns"],
                                      "categorical": t["categorical_columns"], "datetime": t["datetime_columns"]}
                                     for t in profile.get("tables", [])],
                          "output_contract": profile.get("output_contract"), "warnings": profile.get("warnings")},
                         ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "contract":
        profile = discover(args.input, args.work)
        raw = read_json(Path(args.work) / "plan.json") if (Path(args.work) / "plan.json").exists() else None
        plan, report = compile_contract(profile, raw, from_agent=raw is not None)
        write_json(Path(args.work) / "plan.resolved.json", plan)
        write_json(Path(args.work) / "contract_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report.get("complete") else 1
    code, result = run_all(args.input, args.work, args.output)
    print(json.dumps({"exit_code": code, "case_id": result.get("case_id"), "status": result.get("status"),
                      "summary": result.get("summary"), "qa": result.get("qa", {}).get("summary"),
                      "result": str(Path(args.output) / "result.json")}, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
