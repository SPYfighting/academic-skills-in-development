import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def command(*args):
    return subprocess.run([sys.executable, "-B", *map(str, args)], text=True, capture_output=True)


def run_pipeline(inp, work, out, plan, expect=0):
    commands = [
        (ROOT / "scripts" / "discover.py", "--input", inp, "--work", work),
        (ROOT / "scripts" / "planlint.py", "--input", inp, "--work", work, "--plan", plan),
        (ROOT / "scripts" / "run.py", "--input", inp, "--work", work, "--output", out, "--plan", plan),
        (ROOT / "scripts" / "validate.py", "--input", inp, "--work", work, "--output", out, "--plan", plan),
    ]
    for cmd in commands:
        proc = command(*cmd)
        if proc.returncode != expect:
            raise AssertionError(f"{cmd}\nrc={proc.returncode}\n{proc.stdout}\n{proc.stderr}")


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
            self.assertEqual(result["required_contract_gaps"], [])
            self.assertEqual(qa["status"], "passed")

    def test_hybrid_contract_and_advisory_requirement(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp, work, out = tmp / "input", tmp / "work", tmp / "output"
            inp.mkdir(); work.mkdir()
            (inp / "data.csv").write_text("group,value\na,1\na,2\nb,3\nb,4\n")
            case = {
                "case_id": "hybrid-test",
                "output_contract": {
                    "summary_statistics": {"type": "object", "required": True, "example": {"n": 4}},
                    "results": {"cleaned": {"type": "path", "required": True}},
                },
            }
            (inp / "case.json").write_text(json.dumps(case))
            (inp / "task.md").write_text("# Test\nSummarize value.\n")
            plan = {"case_id": "hybrid-test", "title": "Hybrid test",
                    "sources": [{"id": "main", "path": "data.csv", "type": "csv"}],
                    "cleaning": {"main": []},
                    "requirements": [{"id": "R1", "requirement": "Advisory only", "evidence": ["resolved-later"]}],
                    "analyses": [{"id": "describe", "type": "descriptive", "dataset": "main", "columns": ["value"]}],
                    "figures": [], "report": {"title": "Report", "summary": "Synthetic", "conclusions": [], "limitations": []},
                    "contract_values": {}, "artifacts": {"results.cleaned": "cleaned/main.csv"},
                    "uncertainties": [], "pending_human": []}
            plan_path = work / "analysis_plan.json"
            plan_path.write_text(json.dumps(plan))
            run_pipeline(inp, work, out, plan_path)
            result = json.loads((out / "result.json").read_text())
            qa = json.loads((out / "qa.json").read_text())
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["required_contract_gaps"], [])
            self.assertEqual(result["output_contract"]["results"]["cleaned"], "cleaned/main.csv")
            self.assertFalse(result["requirements_matrix"][0]["evidence"][0]["resolved"])
            self.assertEqual(qa["status"], "passed")
            self.assertTrue(any(w["name"].startswith("requirement_advisory") for w in qa["warnings"]))


    def test_draft_plan_alias_contract_and_auto_conclusions(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp, work, out = tmp / "input", tmp / "work", tmp / "output"
            inp.mkdir(); work.mkdir()
            (inp / "data.csv").write_text("group,value\na,1\na,2\na,3\nb,4\nb,5\nb,6\n")
            case = {"case_id": "draft-test", "output_contract": {
                "cleaned_dataset": {"type": "path", "required": True},
                "statistical_summary": {"type": "object", "required": True},
                "plot_files": {"type": "list", "required": True},
                "analysis_report": {"type": "path", "required": True},
            }}
            (inp / "case.json").write_text(json.dumps(case))
            (inp / "task.md").write_text("# Draft test\nCompare value by group and plot the result.\n")
            command(ROOT / "scripts" / "discover.py", "--input", inp, "--work", work)
            draft = command(ROOT / "scripts" / "draft_plan.py", "--input", inp, "--work", work)
            self.assertEqual(draft.returncode, 0, draft.stdout + draft.stderr)
            draft_obj = json.loads((work / "analysis_plan.draft.json").read_text())
            self.assertTrue(draft_obj["draft_metadata"]["review_required"])
            self.assertIn("compare_groups", [a["id"] for a in draft_obj["analyses"]])
            plan_path = work / "analysis_plan.json"
            plan_path.write_text(json.dumps(draft_obj))
            run_pipeline(inp, work, out, plan_path)
            result = json.loads((out / "result.json").read_text())
            report = (out / "report.md").read_text()
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["required_contract_gaps"], [])
            self.assertTrue(result["auto_conclusions"])
            self.assertIn("Computed summaries", report)
            self.assertIsNotNone(result["output_contract"]["cleaned_dataset"])
            self.assertIsNotNone(result["output_contract"]["statistical_summary"])
            self.assertIsNotNone(result["output_contract"]["plot_files"])
            self.assertEqual(result["output_contract"]["analysis_report"], "report.md")


    def test_compiler_answer_contract_paths_and_repair_loop(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp, work, out = tmp / "input", tmp / "work", tmp / "output"
            inp.mkdir(); work.mkdir()
            (inp / "data.csv").write_text("group,value\na,1\na,2\na,3\nb,4\nb,5\nb,6\nc,7\nc,8\nc,9\n")
            (inp / "dictionary.md").write_text("| Field | Type | Unit | Description |\n|---|---|---|---|\n| group | categorical | none | experimental group |\n| value | numeric | a.u. | measured value |\n")
            case = {"case_id": "compiler-test", "output_contract": {
                "cleaned_data": {"type": "path", "required": True, "path": "exports/cleaned.csv"},
                "analysis_report": {"type": "path", "required": True, "filename": "exports/report.md"},
            }}
            (inp / "case.json").write_text(json.dumps(case))
            (inp / "task.md").write_text("# Compiler test\nCompare value by group, report pairwise differences, and give a direct answer.\n")
            command(ROOT / "scripts" / "discover.py", "--input", inp, "--work", work)
            compiled = command(ROOT / "scripts" / "compile_task.py", "--input", inp, "--work", work)
            self.assertEqual(compiled.returncode, 0, compiled.stdout + compiled.stderr)
            draft = json.loads((work / "analysis_plan.draft.json").read_text())
            self.assertTrue(draft["draft_metadata"]["answer_required"])
            self.assertTrue(draft["analyses"][0]["pairwise"])
            dictionary = json.loads((work / "data_dictionary.json").read_text())
            self.assertGreaterEqual(dictionary["field_count"], 2)
            plan_path = work / "analysis_plan.json"
            plan_path.write_text(json.dumps(draft))
            repair = command(ROOT / "scripts" / "repair_loop.py", "--input", inp, "--work", work,
                             "--output", out, "--plan", plan_path, "--max-iterations", 2)
            self.assertEqual(repair.returncode, 0, repair.stdout + repair.stderr)
            result = json.loads((out / "result.json").read_text())
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["answer_source"], "computed")
            self.assertTrue((out / "exports" / "cleaned.csv").is_file())
            self.assertTrue((out / "exports" / "report.md").is_file())
            self.assertEqual(result["output_contract"]["cleaned_data"], "exports/cleaned.csv")
            self.assertEqual(result["output_contract"]["analysis_report"], "exports/report.md")
            self.assertTrue("pairwise" in result["analyses"]["compare_groups"] or "pairwise_tukey" in result["analyses"]["compare_groups"])

    def test_planlint_stops_bad_column(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp, work, out = tmp / "input", tmp / "work", tmp / "output"
            inp.mkdir(); work.mkdir()
            (inp / "data.csv").write_text("group,value\na,1\nb,2\n")
            (inp / "case.json").write_text(json.dumps({"case_id": "lint-test", "output_contract": {"report": {"type": "path", "required": True}}}))
            (inp / "task.md").write_text("# Test\nSummarize.\n")
            plan = {"case_id": "lint-test", "title": "Lint test",
                    "sources": [{"id": "main", "path": "data.csv", "type": "csv"}],
                    "cleaning": {"main": []},
                    "analyses": [{"id": "bad", "type": "descriptive", "dataset": "main", "columns": ["missing"]}],
                    "figures": [], "report": {"title": "Report", "summary": "Synthetic", "conclusions": [], "limitations": []},
                    "contract_values": {}, "artifacts": {"report": "report.md"}, "uncertainties": [], "pending_human": []}
            plan_path = work / "analysis_plan.json"
            plan_path.write_text(json.dumps(plan))
            command(ROOT / "scripts" / "discover.py", "--input", inp, "--work", work)
            lint = command(ROOT / "scripts" / "planlint.py", "--input", inp, "--work", work, "--plan", plan_path)
            self.assertEqual(lint.returncode, 2)
            run = command(ROOT / "scripts" / "run.py", "--input", inp, "--work", work, "--output", out, "--plan", plan_path)
            self.assertEqual(run.returncode, 2)
            result = json.loads((out / "result.json").read_text())
            self.assertEqual(result["status"], "partial")
            self.assertTrue(any(e.get("stage") == "planlint" for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
