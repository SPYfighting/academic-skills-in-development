import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SUBMISSION = Path(__file__).resolve().parents[1]
SCRIPTS = SUBMISSION / "scripts"


def invoke(*args, expected=0):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    completed = subprocess.run([sys.executable, "-B", *map(str, args)], text=True,
                               capture_output=True, env=env)
    assert completed.returncode == expected, (completed.returncode, completed.stdout, completed.stderr)
    return completed


def minimal_case(tmp_path):
    source = SUBMISSION / "examples" / "minimal"
    input_dir = tmp_path / "input"
    shutil.copytree(source, input_dir)
    work = tmp_path / "work"
    invoke(SCRIPTS / "discover.py", "--input", input_dir, "--work", work)
    return input_dir, work, input_dir / "analysis_plan.json"


def test_preflight_positive_compiles_exact_task_and_accepts_complete_plan(tmp_path):
    input_dir, work, plan = minimal_case(tmp_path)
    completed = invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work)
    assert json.loads(completed.stdout)["status"] == "compiled"
    compiled = json.loads((work / "task_contract.json").read_text())
    original_task = (input_dir / "task.md").read_text()
    assert compiled["requirements"] == [{
        "id": "REQ-L003", "source": "task.md:L3", "text": original_task.splitlines()[2].strip()
    }]
    assert {field["path"] for field in compiled["output_contract_fields"]} == {
        "case_id", "descriptive_statistics", "group_comparison", "report", "quality"
    }
    assert "design" not in compiled and "units" not in compiled and "method" not in compiled
    invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work, "--plan", plan)
    report = json.loads((work / "preflight.json").read_text())
    assert report["status"] == "passed"
    assert report["error_count"] == 0
    assert report["requirement_count"] == report["bound_requirement_count"] == 1
    assert all(row["passed"] or row["severity"] == "warning" for row in report["checks"])


def test_preflight_negative_rejects_missing_task_binding(tmp_path):
    input_dir, work, plan_path = minimal_case(tmp_path)
    plan = json.loads(plan_path.read_text())
    plan["requirement_bindings"] = {}
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work, "--plan", plan_path, expected=2)
    report = json.loads((work / "preflight.json").read_text())
    failures = {row["code"] for row in report["checks"] if not row["passed"]}
    assert "requirement_bound:REQ-L003" in failures
    assert report["status"] == "failed"


def test_preflight_negative_rejects_unresolved_required_contract_field(tmp_path):
    input_dir, work, plan_path = minimal_case(tmp_path)
    case_path = input_dir / "case.json"
    case = json.loads(case_path.read_text())
    case["output_contract"]["custom_required_number"] = {"type": "number", "required": True}
    case_path.write_text(json.dumps(case), encoding="utf-8")
    invoke(SCRIPTS / "discover.py", "--input", input_dir, "--work", work)
    invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work, "--plan", plan_path, expected=2)
    report = json.loads((work / "preflight.json").read_text())
    failures = {row["code"] for row in report["checks"] if not row["passed"]}
    assert "required_contract_resolvable:custom_required_number" in failures


def test_analyze_negative_fails_closed_on_stale_plan_preflight(tmp_path):
    input_dir, work, plan_path = minimal_case(tmp_path)
    invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work, "--plan", plan_path)
    plan = json.loads(plan_path.read_text())
    plan["title"] = "Changed after preflight"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    output = tmp_path / "output"
    invoke(SCRIPTS / "analyze.py", "--input", input_dir, "--work", work,
           "--output", output, "--plan", plan_path, expected=2)
    result = json.loads((output / "result.json").read_text())
    assert result["status"] == "partial"
    assert result["analyses"] == {}
    assert result["errors"][0]["stage"] == "preflight"
    assert "Stale preflight" in result["errors"][0]["error"]


def test_compile_only_does_not_guess_design_units_pairing_or_method(tmp_path):
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    (input_dir / "data.csv").write_text("group,value\nA,1\nB,2\n", encoding="utf-8")
    task = "Compare the measurements and report the result."
    (input_dir / "task.md").write_text(task + "\n", encoding="utf-8")
    (input_dir / "case.json").write_text(json.dumps({
        "case_id": "no-inference-test", "output_contract": {"result": {"required": True}}
    }), encoding="utf-8")
    work = tmp_path / "work"
    invoke(SCRIPTS / "discover.py", "--input", input_dir, "--work", work)
    invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work)
    compiled = json.loads((work / "task_contract.json").read_text())
    template = json.loads((work / "analysis_plan.template.json").read_text())
    assert compiled["requirements"][0]["text"] == task
    assert template["analyses"] == []
    assert template["units"] == {"group": None, "value": None}
    assert all(key not in compiled for key in ("design", "pairing", "method", "units"))
