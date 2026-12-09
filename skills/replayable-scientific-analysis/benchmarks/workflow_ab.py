#!/usr/bin/env python3
"""Local workflow A/B on synthetic data; not a model-agent benchmark."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd):
    return subprocess.run([sys.executable, "-B", *map(str, cmd)], text=True, capture_output=True)


def main():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td); inp = tmp / "input"; inp.mkdir()
        (inp / "data.csv").write_text("group,value\na,1\na,2\na,3\nb,4\nb,5\nb,6\n")
        (inp / "case.json").write_text(json.dumps({"case_id": "ab-demo", "output_contract": {
            "cleaned_data": {"type": "path", "required": True},
            "statistical_summary": {"type": "object", "required": True},
            "report": {"type": "path", "required": True}}}))
        (inp / "task.md").write_text("# A/B demo\nCompare value by group and write a direct answer.\n")
        baseline = tmp / "baseline"; baseline.mkdir()
        baseline_code = "import pandas as pd,json; d=pd.read_csv('data.csv'); r=d.groupby('group')['value'].mean().to_dict(); open('report.md','w').write(str(r)); json.dump({'means':r},open('result.json','w'))"
        t0 = time.time()
        b = subprocess.run([sys.executable, "-c", baseline_code], cwd=inp, text=True, capture_output=True)
        baseline_time = time.time() - t0
        # Move baseline outputs out of input so discovery only sees source files.
        for n in ("report.md", "result.json"):
            shutil.move(str(inp / n), str(baseline / n))
        work, out = tmp / "work", tmp / "output"
        t0 = time.time()
        commands = [
            (ROOT / "scripts" / "discover.py", "--input", inp, "--work", work),
            (ROOT / "scripts" / "compile_task.py", "--input", inp, "--work", work),
        ]
        for cmd in commands:
            p = run(cmd)
            if p.returncode: raise SystemExit(p.stdout + p.stderr)
        plan = work / "analysis_plan.json"
        shutil.copy2(work / "analysis_plan.draft.json", plan)
        p = run((ROOT / "scripts" / "repair_loop.py", "--input", inp, "--work", work,
                 "--output", out, "--plan", plan, "--max-iterations", 2))
        skill_time = time.time() - t0
        if p.returncode: raise SystemExit(p.stdout + p.stderr)
        result = json.loads((out / "result.json").read_text())
        qa = json.loads((out / "qa.json").read_text())
        contract = result.get("output_contract") or {}
        report = {
            "kind": "synthetic_workflow_ab_not_model_ab",
            "baseline": {"returncode": b.returncode, "seconds": baseline_time, "artifacts": 2,
                         "contract_fields_filled": 0, "qa_checks": 0},
            "skill": {"returncode": p.returncode, "seconds": skill_time,
                      "artifacts": sum(len(v) for v in result.get("artifacts", {}).values()),
                      "contract_fields_filled": sum(v is not None for v in contract.values()),
                      "qa_checks": len(qa.get("checks", [])), "qa_status": qa.get("status")},
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
