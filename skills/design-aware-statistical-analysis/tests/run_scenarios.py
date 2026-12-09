#!/usr/bin/env python3
"""Run synthetic end-to-end scenarios; these are not official cases or answers."""
import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pandas as pd


def write_case(root, name, frame, design, extra=None, units=None, method="auto", sqlite=False):
    case_dir = root / name / "input"
    case_dir.mkdir(parents=True, exist_ok=True)
    source_path = "measurements.csv"
    if sqlite:
        source_path = "measurements.db"
        connection = sqlite3.connect(case_dir / source_path)
        frame.to_sql("measurements", connection, index=False, if_exists="replace")
        connection.close()
        source = {"id": "main", "path": source_path, "type": "sqlite", "table": "measurements", "duplicate_policy": "report"}
    else:
        frame.to_csv(case_dir / source_path, index=False)
        source = {"id": "main", "path": source_path, "type": "csv", "duplicate_policy": "report"}
    analysis = {"id": "primary", "dataset": "main", **design, **(extra or {})}
    plan = {"case_id": name, "title": "SYNTHETIC " + name, "sources": [source],
            "units": units or {}, "confidence": .95, "seed": 20261209, "bootstrap_samples": 200,
            "analyses": [analysis], "figures": [],
            "contract_values": {"analysis": "$analysis.primary", "report": "$artifact.report"},
            "requirement_bindings": {"REQ-L001": {
                "disposition": "planned", "analyses": ["primary"], "artifacts": ["report.md", "result.json:quality"],
                "contract_fields": ["analysis", "quality"],
                "note": "Synthetic scenario plan explicitly follows its one-line task; no design, unit, pairing, or method inference."}},
            "pending_human": []}
    case = {"case_id": name, "title": "SYNTHETIC; not official",
            "data_dictionary": {"note": "Synthetic test only; design is explicitly encoded in analysis_plan.json"},
            "output_contract": {"case_id": {"required": True}, "analysis": {"required": True}, "report": {"required": True},
                                "quality": {"required": True}, "sources": {"required": True}}}
    (case_dir / "case.json").write_text(json.dumps(case), encoding="utf-8")
    (case_dir / "task.md").write_text("Synthetic self-test. Use the explicitly saved method: " + method + ".", encoding="utf-8")
    (case_dir / "analysis_plan.json").write_text(json.dumps(plan), encoding="utf-8")
    return case_dir


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    scripts = Path(__file__).resolve().parents[1] / "scripts"
    cases = []
    independent = pd.DataFrame({"group": ["A"] * 5 + ["B"] * 5,
                                "value": [1., 2., 3., 4., 5., 3., 4., 5., 6., 7.]})
    cases.append((write_case(root, "independent", independent,
        {"type": "group_comparison", "design": "independent", "outcome": "value", "group": "group", "group_order": ["A", "B"], "method": "welch_t"},
        units={"value": "mm"}), 0))
    multi = pd.DataFrame({"group": list("A" * 5 + "B" * 5 + "C" * 5),
                          "value": [1., 2., 3., 4., 5., 2., 3., 4., 5., 6., 5., 6., 7., 8., 9.]})
    cases.append((write_case(root, "multi", multi,
        {"type": "group_comparison", "design": "independent", "outcome": "value", "group": "group", "group_order": ["A", "B", "C"], "method": "auto"},
        units={"value": "cm"}), 0))
    paired_frame = pd.DataFrame({"before": [1., 2., 3., 4., 5., 6.], "after": [2., 3., 3., 5., 7., 8.]})
    cases.append((write_case(root, "paired", paired_frame,
        {"type": "group_comparison", "design": "paired_wide", "before": "before", "after": "after", "outcome": "after", "method": "paired_t"},
        units={"after": "s"}), 0))
    paired_long_frame = pd.DataFrame({"subject": [str(i) for i in range(6) for _ in range(2)],
                                      "time": ["pre", "post"] * 6,
                                      "value": [x for pair in zip([1., 2., 3., 4., 5., 6.], [2., 3., 3., 5., 7., 8.]) for x in pair]})
    cases.append((write_case(root, "paired_long", paired_long_frame,
        {"type": "group_comparison", "design": "paired_long", "outcome": "value", "group": "time", "subject_id": "subject", "condition_before": "pre", "condition_after": "post", "method": "paired_t"},
        units={"value": "s"}), 0))
    categorical_frame = pd.DataFrame({"arm": ["A"] * 10 + ["B"] * 10,
                                      "response": ["yes"] + ["no"] * 9 + ["yes"] * 8 + ["no"] * 2})
    cases.append((write_case(root, "categorical", categorical_frame,
        {"type": "categorical_association", "row": "arm", "column": "response", "row_order": ["A", "B"], "column_order": ["yes", "no"], "method": "auto"}), 0))
    zero = pd.DataFrame({"group": ["A", "A", "B", "B"], "value": [1., 1., 2., 2.]})
    cases.append((write_case(root, "small_zero_variance", zero,
        {"type": "group_comparison", "design": "independent", "outcome": "value", "group": "group", "group_order": ["A", "B"], "method": "auto"}), 2))
    cases.append((write_case(root, "sqlite", independent,
        {"type": "group_comparison", "design": "independent", "outcome": "value", "group": "group", "group_order": ["A", "B"], "method": "student_t"},
        units={"value": "mg"}, sqlite=True), 0))
    summary = []
    for case_dir, expected_code in cases:
        name = case_dir.parent.name
        work, output = case_dir.parent / "work", case_dir.parent / "output"
        commands = [
            [sys.executable, str(scripts / "discover.py"), "--input", str(case_dir), "--work", str(work)],
            [sys.executable, str(scripts / "preflight.py"), "--input", str(case_dir), "--work", str(work), "--plan", str(case_dir / "analysis_plan.json")],
            [sys.executable, str(scripts / "analyze.py"), "--input", str(case_dir), "--work", str(work), "--output", str(output), "--plan", str(case_dir / "analysis_plan.json")],
            [sys.executable, str(scripts / "verify.py"), "--output", str(output), "--plan", str(case_dir / "analysis_plan.json")]
        ]
        codes = []
        for command in commands:
            completed = subprocess.run(command, text=True, capture_output=True)
            codes.append(completed.returncode)
            if completed.returncode not in (0, 2) or (command[1].endswith("verify.py") and completed.returncode != 0):
                print(completed.stdout, completed.stderr)
                raise RuntimeError(name + " failed: " + " ".join(command))
        if codes[1] != 0 or codes[2] != expected_code:
            raise AssertionError((name, codes, expected_code))
        result = json.loads((output / "result.json").read_text())
        qa = json.loads((output / "qa.json").read_text())
        summary.append({"case": name, "status": result["status"], "codes": codes,
                        "method": result["analyses"]["primary"].get("method"),
                        "analysis_status": result["analyses"]["primary"].get("status"),
                        "qa": qa["status"], "qa_checks": len(qa["checks"])})
    (root / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
