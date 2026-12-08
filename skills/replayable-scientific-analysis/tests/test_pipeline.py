import json
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_pipeline(inp, work, out, plan):
    commands = [
        [sys.executable, "-B", str(ROOT / "scripts" / "discover.py"), "--input", str(inp), "--work", str(work)],
        [sys.executable, "-B", str(ROOT / "scripts" / "run.py"), "--input", str(inp), "--work", str(work),
         "--output", str(out), "--plan", str(plan)],
        [sys.executable, "-B", str(ROOT / "scripts" / "validate.py"), "--input", str(inp), "--work", str(work),
         "--output", str(out), "--plan", str(plan)],
    ]
    for cmd in commands:
        proc = subprocess.run(cmd, text=True, capture_output=True)
        if proc.returncode != 0:
            raise AssertionError(proc.stdout + proc.stderr)


class PipelineSmokeTest(unittest.TestCase):
    def test_example_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp = tmp / "input"
            shutil.copytree(ROOT / "examples" / "minimal_case", inp)
            work, out = tmp / "work", tmp / "output"
            run_pipeline(inp, work, out, inp / "analysis_plan.json")
            result = json.loads((out / "result.json").read_text())
            qa = json.loads((out / "qa.json").read_text())
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["contract_gaps"], [])
            self.assertEqual(result["requirement_gaps"], [])
            self.assertEqual(qa["status"], "passed")

    def test_join_nested_contract_and_regression(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp, work, out = tmp / "input", tmp / "work", tmp / "output"
            inp.mkdir(); work.mkdir()
            (inp / "specimens.csv").write_text("specimen_id,condition\nS1,control\nS2,control\nS3,treatment\nS4,treatment\n")
            (inp / "measurements.csv").write_text("specimen_id,x,y\nS1,1.0,2.1\nS1,1.2,2.4\nS2,1.1,2.2\nS3,2.0,4.1\nS4,2.2,4.5\n")
            (inp / "case.json").write_text(json.dumps({"case_id": "join-test", "output_contract": {
                "results": {"cleaned": {"type": "path", "required": True},
                            "model": {"type": "object", "required": True}},
                "requirements": {"type": "array", "required": True}}}))
            (inp / "task.md").write_text("# Join test\nJoin and regress.\n")
            plan = {"case_id": "join-test", "title": "Join test",
                    "sources": [{"id": "specimens", "path": "specimens.csv", "type": "csv"},
                                {"id": "measurements", "path": "measurements.csv", "type": "csv"}],
                    "cleaning": {"specimens": [], "measurements": [{"op": "standardize", "columns": ["x"], "method": "zscore"}]},
                    "joins": [{"id": "joined", "left": "measurements", "right": "specimens", "on": "specimen_id",
                               "how": "left", "validate": "many_to_one"}],
                    "requirements": [{"id": "R1", "requirement": "Join and regress", "evidence": ["model"], "required": True}],
                    "analyses": [{"id": "model", "type": "regression", "dataset": "joined", "formula": "y ~ x__z + C(condition)"}],
                    "figures": [], "report": {"title": "Join report", "summary": "Synthetic", "conclusions": [], "limitations": []},
                    "contract_values": {}, "artifacts": {"results.cleaned": "cleaned/joined.csv"},
                    "uncertainties": [], "pending_human": []}
            plan_path = work / "analysis_plan.json"
            plan_path.write_text(json.dumps(plan))
            run_pipeline(inp, work, out, plan_path)
            result = json.loads((out / "result.json").read_text())
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["output_contract"]["results"]["cleaned"], "cleaned/joined.csv")
            self.assertTrue(any(x["op"] == "join" for x in result["cleaning_ledger"]))

    def test_classification_recompute(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp, work, out = tmp / "input", tmp / "work", tmp / "output"
            inp.mkdir(); work.mkdir()
            rng = random.Random(7)
            rows = ["x1,x2,target"]
            for i in range(90):
                cls = i % 3
                rows.append(f"{cls + rng.gauss(0, .2)},{cls * 2 + rng.gauss(0, .2)},c{cls}")
            (inp / "data.csv").write_text("\n".join(rows) + "\n")
            (inp / "case.json").write_text(json.dumps({"case_id": "classification-test", "output_contract": {
                "classification": {"type": "object", "required": True}}}))
            (inp / "task.md").write_text("# Classification test\nBuild a baseline.\n")
            plan = {"case_id": "classification-test", "title": "Classification test",
                    "sources": [{"id": "main", "path": "data.csv", "type": "csv"}],
                    "cleaning": {"main": []}, "joins": [],
                    "requirements": [{"id": "R1", "requirement": "Held-out baseline", "evidence": ["classifier"], "required": True}],
                    "analyses": [{"id": "classifier", "type": "classification", "dataset": "main", "target": "target",
                                  "features": ["x1", "x2"], "random_state": 42}],
                    "figures": [{"id": "confusion", "type": "confusion_matrix", "analysis": "classifier", "title": "Confusion matrix"}],
                    "report": {"title": "Classification report", "summary": "Synthetic", "conclusions": [], "limitations": []},
                    "contract_values": {}, "artifacts": {}, "uncertainties": [], "pending_human": []}
            plan_path = work / "analysis_plan.json"
            plan_path.write_text(json.dumps(plan))
            run_pipeline(inp, work, out, plan_path)
            result = json.loads((out / "result.json").read_text())
            self.assertEqual(result["status"], "completed")
            self.assertGreater(result["output_contract"]["classification"]["accuracy"], 0.8)


if __name__ == "__main__":
    unittest.main()
