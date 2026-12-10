import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

SUBMISSION = Path(__file__).resolve().parents[1]
SCRIPTS = SUBMISSION / "scripts"
sys.path.insert(0, str(SCRIPTS))
from interpretation import build_interpretation_record
from stats_methods import categorical, independent_groups, paired


def invoke(*args, expected=0):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    completed = subprocess.run([sys.executable, "-B", *map(str, args)], text=True,
                               capture_output=True, env=env)
    assert completed.returncode == expected, (completed.returncode, completed.stdout, completed.stderr)
    return completed


def run_minimal(tmp_path):
    input_dir = tmp_path / "input"
    shutil.copytree(SUBMISSION / "examples" / "minimal", input_dir)
    work, output = tmp_path / "work", tmp_path / "output"
    plan = input_dir / "analysis_plan.json"
    invoke(SCRIPTS / "discover.py", "--input", input_dir, "--work", work)
    invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work, "--plan", plan)
    invoke(SCRIPTS / "analyze.py", "--input", input_dir, "--work", work,
           "--output", output, "--plan", plan)
    return input_dir, work, output, plan


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def failed_check(output, name):
    qa = read_json(output / "qa.json")
    assert qa["status"] == "failed"
    assert any(row["check"] == name and not row["passed"] for row in qa["failures"])


def test_positive_cards_bind_descriptive_and_inferential_values_and_report(tmp_path):
    _, _, output, plan = run_minimal(tmp_path)
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan)
    result = read_json(output / "result.json")
    assert set(result["analyses"]) == {"describe", "compare"}
    for analysis_id, analysis in result["analyses"].items():
        card = analysis["interpretation_record"]
        assert card["analysis_id"] == analysis_id
        assert card["status"] == analysis["status"]
        assert card["estimate"] == analysis.get("estimate")
        assert card["effect_size"] == analysis.get("effect_size")
        assert card["narrative"] in (output / "report.md").read_text(encoding="utf-8")
    compare = result["analyses"]["compare"]
    assert compare["interpretation_record"]["direction"]["estimate"] == "A minus B; group order is explicit"
    assert compare["interpretation_record"]["units"]["estimate"] == "mm"
    assert compare["interpretation_record"]["units"]["effect_size"] == "dimensionless"
    assert read_json(output / "analysis" / "interpretation_index.json") == {
        key: value["interpretation_record"] for key, value in result["analyses"].items()}


def test_positive_card_generation_does_not_modify_statistics_and_covers_limited():
    arrays = [np.array([1., 2., 3., 4.]), np.array([3., 4., 5., 6.])]
    result = independent_groups(arrays, ["A", "B"], requested="welch_t", pairwise=False, unit="mm")
    before = copy.deepcopy(result)
    card = build_interpretation_record("compare", result)
    assert result == before
    assert card["statistic"] == before["statistic"]
    assert card["estimate"] == before["estimate"]
    assert card["effect_size"] == before["effect_size"]
    categorical_result = categorical(np.array([[10, 10], [10, 10]]), requested="chi_square", bootstrap_samples=50)
    categorical_card = build_interpretation_record("categorical", categorical_result)
    assert categorical_card["additional_effect"] == categorical_result["additional_effect"]
    assert "dimensionless" in categorical_card["narrative"]
    limited = independent_groups([np.array([1., 1.]), np.array([2., 2.])], ["A", "B"], requested="welch_t")
    limited_card = build_interpretation_record("limited", limited)
    assert limited_card["status"] == "limited"
    assert limited_card["p_value"] is None and limited_card["statistic"] is None
    assert limited_card["p_value_interpretation"]["category"] == "not_estimable"
    assert "not evidence of no effect" in limited_card["narrative"]


def test_positive_paired_and_failed_cards(tmp_path):
    paired_result = paired(np.array([1., 2., 3.]), np.array([2., 4., 4.]), requested="paired_t", unit="s")
    paired_card = build_interpretation_record("paired", paired_result)
    assert paired_card["direction"]["estimate"] == "after minus before"
    assert paired_card["units"]["estimate"] == "s"

    input_dir, work, output, plan_path = run_minimal(tmp_path)
    plan = read_json(plan_path)
    plan["analyses"][1]["outcome"] = "column_not_present"
    plan["units"]["column_not_present"] = "mm"
    write_json(plan_path, plan)
    invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work, "--plan", plan_path)
    invoke(SCRIPTS / "analyze.py", "--input", input_dir, "--work", work,
           "--output", output, "--plan", plan_path, expected=2)
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan_path)
    result = read_json(output / "result.json")
    failed = result["analyses"]["compare"]
    assert failed["status"] == "failed"
    assert failed["interpretation_record"]["p_value_interpretation"]["category"] == "not_estimable"
    assert failed["interpretation_record"]["narrative"] in (output / "report.md").read_text(encoding="utf-8")


def test_negative_missing_card_is_rejected(tmp_path):
    _, _, output, plan = run_minimal(tmp_path)
    path = output / "result.json"
    result = read_json(path)
    del result["analyses"]["compare"]["interpretation_record"]
    write_json(path, result)
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan, expected=1)
    failed_check(output, "compare.interpretation.exists")


def test_negative_tampered_card_number_is_rejected(tmp_path):
    _, _, output, plan = run_minimal(tmp_path)
    path = output / "result.json"
    result = read_json(path)
    result["analyses"]["compare"]["interpretation_record"]["p_value"] = 0.123456
    write_json(path, result)
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan, expected=1)
    failed_check(output, "compare.interpretation.p_value")


def test_negative_tampered_direction_is_rejected(tmp_path):
    _, _, output, plan = run_minimal(tmp_path)
    path = output / "result.json"
    result = read_json(path)
    result["analyses"]["compare"]["interpretation_record"]["direction"]["estimate"] = "B minus A"
    write_json(path, result)
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan, expected=1)
    failed_check(output, "compare.interpretation.direction")


def test_negative_stale_interpretation_index_is_rejected(tmp_path):
    _, _, output, plan = run_minimal(tmp_path)
    path = output / "analysis" / "interpretation_index.json"
    index = read_json(path)
    index["compare"]["estimate"]["value"] = 999
    write_json(path, index)
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan, expected=1)
    failed_check(output, "interpretation_index_matches_result")
