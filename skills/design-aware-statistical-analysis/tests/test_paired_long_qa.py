"""Positive and real-tampering tests for independent paired-long numerical QA."""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from run_scenarios import write_case

SUBMISSION = Path(__file__).resolve().parents[1]
SCRIPTS = SUBMISSION / "scripts"
EXPECTED_PAIRED_LONG_CHECKS = {
    "paired_long.n_pairs",
    "paired_long.statistic",
    "paired_long.df",
    "paired_long.p_value",
    "paired_long.mean",
    "paired_long.ci_low",
    "paired_long.ci_high",
    "paired_long.effect_size",
    "paired_long.direction",
}


def invoke(*args, expected=0):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    completed = subprocess.run([sys.executable, "-B", *map(str, args)], text=True,
                               capture_output=True, env=env)
    assert completed.returncode == expected, (completed.returncode, completed.stdout, completed.stderr)
    return completed


@pytest.fixture
def paired_long_run(tmp_path):
    before = [1., 2., 3., 4., 5., 6.]
    after = [2., 3., 3., 5., 7., 8.]
    frame = pd.DataFrame({
        "subject": [str(i) for i in range(6) for _ in range(2)],
        "time": ["pre", "post"] * 6,
        "value": [x for pair in zip(before, after) for x in pair],
    })
    input_dir = write_case(tmp_path, "paired_long", frame, {
        "type": "group_comparison", "design": "paired_long", "outcome": "value",
        "group": "time", "subject_id": "subject", "condition_before": "pre",
        "condition_after": "post", "method": "paired_t",
    }, units={"value": "s"})
    work, output = tmp_path / "work", tmp_path / "output"
    plan = input_dir / "analysis_plan.json"
    invoke(SCRIPTS / "discover.py", "--input", input_dir, "--work", work)
    invoke(SCRIPTS / "preflight.py", "--input", input_dir, "--work", work, "--plan", plan)
    invoke(SCRIPTS / "analyze.py", "--input", input_dir, "--work", work,
           "--output", output, "--plan", plan)
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan)
    return output, plan, np.asarray(after) - np.asarray(before)


def load_result(output):
    return json.loads((output / "result.json").read_text(encoding="utf-8"))


def load_qa(output):
    return json.loads((output / "qa.json").read_text(encoding="utf-8"))


def test_paired_long_positive_independent_numeric_recalculation(paired_long_run):
    output, plan, differences = paired_long_run
    result = load_result(output)["analyses"]["primary"]
    qa = load_qa(output)
    checks = {row["check"]: row for row in qa["checks"]}
    assert qa["status"] == "passed"
    assert EXPECTED_PAIRED_LONG_CHECKS <= set(checks)
    assert all(checks[name]["passed"] for name in EXPECTED_PAIRED_LONG_CHECKS)

    n = len(differences)
    mean = np.mean(differences)
    sd = np.std(differences, ddof=1)
    t = mean / (sd / math.sqrt(n))
    half = stats.t.ppf(.975, n - 1) * sd / math.sqrt(n)
    assert result["n_pairs"] == n == 6
    assert result["statistic"] == pytest.approx(t)
    assert result["df"] == n - 1
    assert result["p_value"] == pytest.approx(2 * stats.t.sf(abs(t), n - 1))
    assert result["estimate"]["value"] == pytest.approx(mean)
    assert result["estimate"]["ci"]["low"] == pytest.approx(mean - half)
    assert result["estimate"]["ci"]["high"] == pytest.approx(mean + half)
    assert result["effect_size"]["value"] == pytest.approx(mean / sd)
    assert result["effect_size"]["direction"] == "post minus pre"


def assert_tamper_detected(paired_long_run, mutate, expected_check):
    output, plan, _ = paired_long_run
    path = output / "result.json"
    result = load_result(output)
    original = json.dumps(result, sort_keys=True)
    mutate(result["analyses"]["primary"])
    assert json.dumps(result, sort_keys=True) != original
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan, expected=1)
    qa = load_qa(output)
    failures = {row["check"] for row in qa["failures"]}
    assert qa["status"] == "failed"
    assert expected_check in failures


def test_paired_long_negative_detects_real_statistic_tampering(paired_long_run):
    def mutate(analysis):
        analysis["statistic"] += 0.5
    assert_tamper_detected(paired_long_run, mutate, "paired_long.statistic")


def test_paired_long_negative_detects_real_p_value_tampering(paired_long_run):
    def mutate(analysis):
        analysis["p_value"] = 0.123456789
    assert_tamper_detected(paired_long_run, mutate, "paired_long.p_value")


def test_paired_long_negative_detects_real_ci_tampering(paired_long_run):
    def mutate(analysis):
        analysis["estimate"]["ci"]["low"] += 0.25
    assert_tamper_detected(paired_long_run, mutate, "paired_long.ci_low")


def test_paired_long_negative_detects_real_direction_tampering(paired_long_run):
    def mutate(analysis):
        analysis["effect_size"]["direction"] = "pre minus post"
    assert_tamper_detected(paired_long_run, mutate, "paired_long.direction")
