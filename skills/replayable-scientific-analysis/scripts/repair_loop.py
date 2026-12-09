#!/usr/bin/env python3
"""Run analysis and validation with a bounded, explicit repair loop."""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--max-iterations", type=int, default=2)
    args = ap.parse_args()
    work = Path(args.work).resolve()
    state_path = work / "repair_state.json"
    state = read_json(state_path) if state_path.is_file() else {"iterations": [], "max_iterations": args.max_iterations}
    history = state.get("iterations") or []
    if len(history) >= args.max_iterations:
        report = {"status": "repair_limit", "history": history,
                  "message": "Repair limit reached; inspect qa.json and preserve honest partial results."}
        write_json(work / "repair_required.json", report)
        print(json.dumps(report, ensure_ascii=False))
        return 2
    iteration = len(history) + 1
    run = subprocess.run([sys.executable, str(Path(__file__).with_name("run.py")), "--input", args.input,
                          "--work", args.work, "--output", args.output, "--plan", args.plan],
                         text=True, capture_output=True)
    val = subprocess.run([sys.executable, str(Path(__file__).with_name("validate.py")), "--input", args.input,
                          "--work", args.work, "--output", args.output, "--plan", args.plan],
                         text=True, capture_output=True)
    qa_path = Path(args.output) / "qa.json"
    qa = read_json(qa_path) if qa_path.is_file() else {"status": "failed", "errors": [{"detail": val.stderr or val.stdout}]}
    row = {"iteration": iteration, "run_returncode": run.returncode, "validate_returncode": val.returncode,
           "qa_status": qa.get("status"), "errors": qa.get("errors", []),
           "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    history.append(row)
    state = {"iterations": history, "max_iterations": args.max_iterations}
    write_json(state_path, state)
    if val.returncode == 0:
        write_json(work / "repair_required.json", {"status": "passed", "history": history})
        print(json.dumps({"status": "passed", "iterations": iteration}, ensure_ascii=False))
        return 0
    report = {"status": "repair_required", "history": history,
              "message": "Edit analysis_plan.json to address qa.json errors, then rerun repair_loop.py."}
    write_json(work / "repair_required.json", report)
    print(json.dumps(report, ensure_ascii=False))
    return 2


if __name__ == "__main__":
    sys.exit(main())
