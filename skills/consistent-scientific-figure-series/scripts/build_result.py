#!/usr/bin/env python3
"""Assemble a truthful result.json; never marks synthetic runs as success."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from contract import (field_value, get_case_id, get_output_contract, load_json,
                      required_result_fields, write_json)


def _known_value(field, base):
    exact = {
        "case_id": "case_id", "status": "status", "figures": "figures",
        "unified_figures": "figures", "series_figures": "figures",
        "figure_files": "figure_files", "outputs": "outputs",
        "asset_map": "asset_mapping", "asset_mapping": "asset_mapping",
        "mapping": "asset_mapping", "asset_to_stage_mapping": "asset_mapping",
        "style": "style_config", "style_config": "style_config",
        "style_configuration": "style_config", "qa": "qa_report",
        "qa_report": "qa_report", "generation_log": "generation_log",
        "generation_runs": "generation_runs", "model_runs": "model_runs",
        "limitations": "limitations", "uncertainties": "limitations",
    }
    if field in exact:
        return base[exact[field]]
    lowered = field.lower()
    if "figure" in lowered:
        return base["figures"]
    if "asset" in lowered or "mapping" in lowered:
        return base["asset_mapping"]
    if "style" in lowered:
        return base["style_config"]
    if lowered.endswith("qa") or "qa_" in lowered:
        return base["qa_report"]
    return None


def parse_override(text):
    key, separator, raw = text.partition("=")
    if not separator or not key:
        raise ValueError("--field must be KEY=JSON_VALUE")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        value = raw
    return key, value


def build(case, mapping, runs, status, overrides, extra_limits):
    case_id = get_case_id(case)
    figures = [{"id": f["id"], "svg": f["svg"], "png": f["png"], "operation": f["operation"]}
               for f in mapping["figures"]]
    run_records = runs.get("runs", []) if isinstance(runs, dict) else runs
    synthetic = any(bool(run.get("synthetic")) for run in run_records if isinstance(run, dict))
    completed = {run.get("figure_id") for run in run_records
                 if isinstance(run, dict) and run.get("status") == "completed"}
    limitations = list(extra_limits)
    if synthetic:
        limitations.append("Synthetic fixture run: no image-generation model was called; structural QA only.")
        status = "partial"
    if completed != {figure["id"] for figure in figures}:
        limitations.append("Not every figure has a completed generation record.")
        if status == "success":
            status = "partial"
    outputs = []
    for figure in figures:
        outputs.extend([figure["svg"], figure["png"]])
    outputs.extend(["asset_map.json", "style.json", "generation_runs.json", "qa.json"])
    base = {
        "case_id": case_id,
        "status": status,
        "figures": figures,
        "figure_files": outputs[:2 * len(figures)],
        "outputs": list(dict.fromkeys(outputs)),
        "asset_mapping": "asset_map.json",
        "style_config": "style.json",
        "generation_log": "generation_runs.json",
        "generation_runs": run_records,
        "model_runs": "generation_runs.json",
        "qa_report": "qa.json",
        "visual_review": {"status": "pending", "reviewer": "harness-agent"},
        "limitations": limitations,
    }
    contract = get_output_contract(case)
    missing_semantics = []
    for field in required_result_fields(contract):
        _, present = field_value(base, field)
        if not present:
            value = _known_value(field, base)
            if value is None:
                missing_semantics.append(field)
            base[field] = value
    for key, value in overrides:
        base[key] = value
    if missing_semantics:
        base["limitations"].append("Unrecognized mandatory result fields need explicit --field values: " + ", ".join(missing_semantics))
        if base["status"] == "success":
            base["status"] = "partial"
    if mapping.get("case_id") != case_id:
        base["limitations"].append("Mapping case_id differs from case.json; correct it before final QA.")
        base["status"] = "partial"
    return base


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--runs", required=True)
    parser.add_argument("--result", required=True)
    parser.add_argument("--status", choices=["success", "partial", "failed"], default="partial")
    parser.add_argument("--field", action="append", default=[], help="Override a contract field with KEY=JSON_VALUE")
    parser.add_argument("--limitation", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        overrides = [parse_override(item) for item in args.field]
        result = build(load_json(args.case), load_json(args.mapping), load_json(args.runs),
                       args.status, overrides, args.limitation)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    write_json(args.result, result)
    print(json.dumps({"ok": True, "result": args.result, "status": result["status"],
                      "limitations": result["limitations"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
