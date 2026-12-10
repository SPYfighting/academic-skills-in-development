#!/usr/bin/env python3
"""Persist each figure checkpoint; permit success only after complete real-run QA."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from build_result import build, parse_override
from contract import load_json
from qa import run_qa


def atomic_write_json(path, data):
    """Replace a JSON snapshot atomically so an interrupted write leaves the last one."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def run_records(runs):
    records = runs.get("runs", []) if isinstance(runs, dict) else runs
    return records if isinstance(records, list) else []


def is_real_call(record):
    return (isinstance(record, dict) and not bool(record.get("synthetic"))
            and record.get("model_call") is True)


def checkpoint(case, mapping, style, runs, output_dir, schema_dir, allow_synthetic=False,
               request_success=False, visual_review_passed=False, overrides=(), extra_limits=()):
    """Write a partial snapshot after any figure; finalize only with every gate green."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    result_path = output_dir / "result.json"
    report_path = output_dir / "qa.json"
    records = run_records(runs)
    figures = mapping.get("figures", [])
    expected_ids = [figure["id"] for figure in figures]

    # Configurations and provenance are persisted before result/QA evaluation.
    atomic_write_json(output_dir / "asset_map.json", mapping)
    atomic_write_json(output_dir / "style.json", style)
    atomic_write_json(output_dir / "generation_runs.json", runs)

    requested_status = "success" if request_success else "partial"
    result = build(case, mapping, runs, requested_status, list(overrides), list(extra_limits))
    result["visual_review"] = ({
        "status": "passed", "reviewer": "harness-agent", "figures": expected_ids,
    } if visual_review_passed else {"status": "pending", "reviewer": "harness-agent"})

    delivered_ids = []
    real_completed_ids = []
    for figure in figures:
        figure_id = figure["id"]
        matching = [record for record in records if isinstance(record, dict)
                    and record.get("figure_id") == figure_id]
        completed = [record for record in matching if record.get("status") == "completed"]
        if (completed and (output_dir / figure["svg"]).is_file()
                and (output_dir / figure["png"]).is_file()):
            delivered_ids.append(figure_id)
        if any(record.get("status") == "completed" and is_real_call(record) for record in matching):
            real_completed_ids.append(figure_id)

    model_calls = sum(1 for record in records if is_real_call(record))
    result["checkpoint"] = {
        "schema_version": "1.0",
        "model_calls": model_calls,
        "expected_figure_ids": expected_ids,
        "delivered_figure_ids": delivered_ids,
        "real_completed_figure_ids": real_completed_ids,
        "success_requested": request_success,
        "qa_ok": False,
        "complete": False,
    }
    atomic_write_json(result_path, result)

    report = run_qa(case, mapping, style, runs, result, output_dir, report_path,
                    Path(schema_dir), allow_synthetic)
    all_real_figures = set(real_completed_ids) == set(expected_ids) and bool(expected_ids)
    visual_ok = result["visual_review"]["status"] == "passed"
    can_succeed = bool(report["ok"] and request_success and all_real_figures and visual_ok
                       and not any(bool(record.get("synthetic")) for record in records
                                   if isinstance(record, dict)))
    if not can_succeed:
        result["status"] = "partial"
        if request_success:
            result["limitations"].append(
                "Success withheld by checkpoint: complete artifact/contract QA, a real completed "
                "model-call record for every figure, and passed visual review are all required."
            )
    else:
        result["status"] = "success"
    result["checkpoint"]["qa_ok"] = bool(report["ok"])
    result["checkpoint"]["complete"] = bool(can_succeed)
    atomic_write_json(result_path, result)

    # Re-run so qa.json always describes the final status and checkpoint metadata.
    report = run_qa(case, mapping, style, runs, result, output_dir, report_path,
                    Path(schema_dir), allow_synthetic)
    result["checkpoint"]["qa_ok"] = bool(report["ok"])
    atomic_write_json(result_path, result)
    atomic_write_json(report_path, report)
    return result, report


def main(argv=None):
    skill_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--style", required=True)
    parser.add_argument("--runs", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--schema-dir", default=str(skill_root / "schemas"))
    parser.add_argument("--allow-synthetic", action="store_true",
                        help="Local fixtures only; synthetic checkpoints can never become success")
    parser.add_argument("--request-success", action="store_true",
                        help="Request final success; exits nonzero unless every final gate passes")
    parser.add_argument("--visual-review-passed", action="store_true",
                        help="Attest only after actually inspecting every final PNG")
    parser.add_argument("--field", action="append", default=[],
                        help="Case-specific truthful result override: KEY=JSON_VALUE; repeat at each checkpoint")
    parser.add_argument("--limitation", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        overrides = [parse_override(item) for item in args.field]
        result, report = checkpoint(
            load_json(args.case), load_json(args.mapping), load_json(args.style), load_json(args.runs),
            args.output, args.schema_dir, args.allow_synthetic, args.request_success,
            args.visual_review_passed, overrides, args.limitation,
        )
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    ok = result["status"] == "success" if args.request_success else True
    print(json.dumps({
        "ok": ok,
        "checkpoint_written": True,
        "status": result["status"],
        "model_calls": result["checkpoint"]["model_calls"],
        "delivered_figure_ids": result["checkpoint"]["delivered_figure_ids"],
        "qa_ok": report["ok"],
        "result": str(Path(args.output) / "result.json"),
        "qa": str(Path(args.output) / "qa.json"),
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
