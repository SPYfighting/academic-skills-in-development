"""Positive, tamper-detection, advisory and idempotency tests for family-wide numerical QA."""
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.multitest import multipletests

from run_scenarios import write_case

SUBMISSION = Path(__file__).resolve().parents[1]
SCRIPTS = SUBMISSION / "scripts"


def invoke(*args, expected=0):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    completed = subprocess.run([sys.executable, "-B", *map(str, args)], text=True,
                               capture_output=True, env=env)
    assert completed.returncode == expected, (completed.returncode, completed.stdout, completed.stderr)
    return completed


def run_case(root, name, frame, analysis, units=None):
    case_dir = write_case(root, name, frame, analysis, units=units or {})
    work, output = root / (name + "-work"), root / (name + "-output")
    plan = case_dir / "analysis_plan.json"
    invoke(SCRIPTS / "discover.py", "--input", case_dir, "--work", work)
    invoke(SCRIPTS / "preflight.py", "--input", case_dir, "--work", work, "--plan", plan)
    invoke(SCRIPTS / "analyze.py", "--input", case_dir, "--work", work,
           "--output", output, "--plan", plan)
    invoke(SCRIPTS / "verify.py", "--output", output, "--plan", plan)
    return output, plan


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def checks_by_name(output):
    return {row["check"]: row for row in load_json(output / "qa.json")["checks"]}


def fresh_copy(output, tmp_path):
    destination = tmp_path / "output"
    shutil.copytree(output, destination)
    return destination


def tamper(output, mutate):
    path = output / "result.json"
    result = load_json(path)
    mutate(result["analyses"]["primary"])
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify(output, plan, strict=False, expected=0):
    args = [SCRIPTS / "verify.py", "--output", output, "--plan", plan]
    if strict:
        args.append("--strict")
    invoke(*args, expected=expected)
    return load_json(output / "qa.json")


@pytest.fixture(scope="module")
def pearson_case(tmp_path_factory):
    x = [1., 2., 2.5, 4., 5.5, 7., 8.5, 9., 11., 12.5]
    y = [2.1, 3.9, 4.2, 6.8, 9.1, 10.2, 12.9, 13.4, 16.8, 18.1]
    frame = pd.DataFrame({"x": x, "y": y})
    return run_case(tmp_path_factory.mktemp("pearson"), "pearson", frame,
                    {"type": "correlation", "x": "x", "y": "y", "method": "pearson"},
                    units={"x": "mg", "y": "mg"})


@pytest.fixture(scope="module")
def kruskal_case(tmp_path_factory):
    frame = pd.DataFrame({
        "arm": [1] * 7 + [2] * 6 + [3] * 8,
        "value": [1., 2., 2., 3., 4., 4., 9., 2., 3., 3., 4., 5., 7.,
                  4., 5., 5., 6., 7., 8., 12., 14.],
    })
    return run_case(tmp_path_factory.mktemp("kruskal"), "kruskal_int", frame,
                    {"type": "group_comparison", "design": "independent", "outcome": "value",
                     "group": "arm", "group_order": [1, 2, 3], "method": "kruskal",
                     "measurement_level": "continuous", "pairwise": True},
                    units={"value": "score"})


@pytest.fixture(scope="module")
def anova_case(tmp_path_factory):
    frame = pd.DataFrame({
        "species": list("A" * 8 + "B" * 8 + "C" * 8),
        "length": [5.1, 4.9, 5.3, 5.0, 5.4, 5.2, 4.8, 5.6,
                   6.0, 5.8, 6.2, 5.9, 6.1, 6.3, 5.7, 6.4,
                   6.6, 6.9, 6.4, 6.7, 7.0, 6.5, 6.8, 6.3],
    })
    return run_case(tmp_path_factory.mktemp("anova"), "anova", frame,
                    {"type": "group_comparison", "design": "independent", "outcome": "length",
                     "group": "species", "group_order": ["A", "B", "C"], "method": "anova",
                     "measurement_level": "continuous", "pairwise": True},
                    units={"length": "cm"})


@pytest.fixture(scope="module")
def paired_case(tmp_path_factory):
    frame = pd.DataFrame({
        "before": [10.1, 11.4, 12.0, 13.6, 14.2, 15.8, 16.3, 17.1],
        "after": [11.2, 12.1, 13.4, 14.0, 15.9, 16.4, 17.9, 18.3],
    })
    return run_case(tmp_path_factory.mktemp("paired"), "paired_wide", frame,
                    {"type": "group_comparison", "design": "paired_wide", "before": "before",
                     "after": "after", "outcome": "after", "method": "paired_t"},
                    units={"after": "s"})


def test_pearson_positive_independent_recalculation(pearson_case):
    output, _ = pearson_case
    result = load_json(output / "result.json")["analyses"]["primary"]
    qa = load_json(output / "qa.json")
    checks = checks_by_name(output)
    for name in ("correlation.pearson.n", "correlation.pearson.df",
                 "correlation.pearson.statistic", "correlation.pearson.p_value",
                 "correlation.pearson.ci_low", "correlation.pearson.ci_high"):
        assert checks[name]["passed"], checks[name]
    assert qa["status"] == "passed"

    frame = pd.read_csv(output / "cleaned" / "main.csv")
    reference = stats.pearsonr(frame["x"], frame["y"])
    interval = reference.confidence_interval(0.95)
    assert result["n"] == len(frame) == 10
    assert result["df"] == 8
    assert result["statistic"] == pytest.approx(reference.statistic)
    assert result["p_value"] == pytest.approx(reference.pvalue)
    assert result["effect_size"]["ci"]["low"] == pytest.approx(interval.low)
    assert result["effect_size"]["ci"]["high"] == pytest.approx(interval.high)


def test_kruskal_holm_positive_with_integer_group_labels(kruskal_case):
    output, _ = kruskal_case
    result = load_json(output / "result.json")["analyses"]["primary"]
    qa = load_json(output / "qa.json")
    checks = checks_by_name(output)
    cleaned = pd.read_csv(output / "cleaned" / "main.csv")
    assert "int" in str(cleaned["arm"].dtype)
    assert result["groups"] == ["1", "2", "3"]
    assert qa["status"] == "passed"
    # Regression for the label-type defect: string group labels must still resolve
    # rows stored as int64; the old code selected zero rows for every group.
    assert checks["kruskal.groups_resolved"]["passed"]
    assert checks["kruskal.groups_resolved"]["actual"] == [7, 6, 8]
    assert checks["kruskal.n:1"]["actual"] == 7
    for name in ("kruskal.statistic", "kruskal.p_value", "kruskal.df", "kruskal.effect_size"):
        assert checks[name]["passed"], checks[name]
    assert checks["kruskal.pairwise_rows"]["actual"] == 3

    arrays = [cleaned.loc[cleaned["arm"] == label, "value"].to_numpy(float) for label in (1, 2, 3)]
    reference = stats.kruskal(*arrays)
    assert result["statistic"] == pytest.approx(reference.statistic)
    assert result["df"] == 2
    raw = [row["p_raw"] for row in result["pairwise"]]
    holm = multipletests(raw, method="holm")[1]
    for row, expected in zip(result["pairwise"], holm):
        assert row["p_adjusted"] == pytest.approx(expected)


def test_anova_tukey_positive_including_formatted_report_values(anova_case):
    output, _ = anova_case
    result = load_json(output / "result.json")["analyses"]["primary"]
    qa = load_json(output / "qa.json")
    checks = checks_by_name(output)
    assert qa["status"] == "passed"
    for name in ("anova.statistic", "anova.p_value", "anova.df_between", "anova.df_within",
                 "anova.eta_squared", "anova.omega_squared", "anova.tukey_rows"):
        assert checks[name]["passed"], checks[name]
    assert result["df"] == {"between": 2, "within": 21}
    assert len(result["pairwise"]) == 3
    tukey_rows = [row for name, row in checks.items() if ".tukey:" in name and name.endswith(".p_adjusted")]
    assert len(tukey_rows) == 3
    assert all(row["passed"] and row["severity"] == "advisory" for row in tukey_rows)

    frame = pd.read_csv(output / "cleaned" / "main.csv")
    arrays = [frame.loc[frame["species"] == g, "length"].to_numpy(float) for g in "ABC"]
    reference = stats.f_oneway(*arrays)
    assert result["statistic"] == pytest.approx(reference.statistic)
    tukey = pairwise_tukeyhsd(np.concatenate(arrays),
                              np.concatenate([[g] * len(a) for g, a in zip("ABC", arrays)]))
    # The stored values are the 4-decimal table values, so the unrounded reference can
    # differ by more than 1e-9 while still being the same reported number.
    gaps = [abs(row["ci"]["low"] - bound) for row, bound in zip(result["pairwise"], tukey.confint[:, 0])]
    assert max(gaps) > 1e-9
    assert max(gaps) < 5.01e-5
    for row, p_value in zip(result["pairwise"], tukey.pvalues):
        assert row["p_adjusted"] == pytest.approx(p_value, abs=5.01e-5)


def test_paired_wide_positive_full_recalculation(paired_case):
    output, _ = paired_case
    result = load_json(output / "result.json")["analyses"]["primary"]
    qa = load_json(output / "qa.json")
    checks = checks_by_name(output)
    for name in ("paired_t.n_pairs", "paired_t.statistic", "paired_t.df", "paired_t.p_value",
                 "paired_t.mean", "paired_t.ci_low", "paired_t.ci_high",
                 "paired_t.effect_size", "paired_t.direction"):
        assert checks[name]["passed"], checks[name]
    assert qa["status"] == "passed"

    frame = pd.read_csv(output / "cleaned" / "main.csv")
    differences = frame["after"].to_numpy(float) - frame["before"].to_numpy(float)
    n = len(differences)
    mean, sd = differences.mean(), differences.std(ddof=1)
    t = mean / (sd / math.sqrt(n))
    half = stats.t.ppf(.975, n - 1) * sd / math.sqrt(n)
    assert result["n_pairs"] == n == 8
    assert result["df"] == n - 1
    assert result["statistic"] == pytest.approx(t)
    assert result["p_value"] == pytest.approx(2 * stats.t.sf(abs(t), n - 1))
    assert result["estimate"]["value"] == pytest.approx(mean)
    assert result["estimate"]["ci"]["low"] == pytest.approx(mean - half)
    assert result["estimate"]["ci"]["high"] == pytest.approx(mean + half)
    assert result["effect_size"]["value"] == pytest.approx(mean / sd)
    assert result["effect_size"]["direction"] == "post minus pre"


def test_strict_detects_tukey_p_adjusted_tampering(anova_case, tmp_path):
    output, plan = anova_case
    copy = fresh_copy(output, tmp_path)
    tamper(copy, lambda analysis: analysis["pairwise"][0].update({"p_adjusted": 0.0123}))
    qa = verify(copy, plan, strict=True, expected=1)
    assert qa["status"] == "failed"
    assert any("tukey:" in row["check"] and row["check"].endswith(".p_adjusted")
               for row in qa["failures"])


def test_strict_detects_holm_p_adjusted_tampering(kruskal_case, tmp_path):
    output, plan = kruskal_case
    copy = fresh_copy(output, tmp_path)
    tamper(copy, lambda analysis: analysis["pairwise"][1].update({"p_adjusted": 0.02}))
    qa = verify(copy, plan, strict=True, expected=1)
    assert qa["status"] == "failed"
    assert "kruskal.pairwise:1 - 3.p_adjusted" in {row["check"] for row in qa["failures"]}


def test_strict_detects_kruskal_statistic_tampering(kruskal_case, tmp_path):
    output, plan = kruskal_case
    copy = fresh_copy(output, tmp_path)

    def mutate(analysis):
        analysis["statistic"] += 1.5

    tamper(copy, mutate)
    qa = verify(copy, plan, strict=True, expected=1)
    assert qa["status"] == "failed"
    assert "kruskal.statistic" in {row["check"] for row in qa["failures"]}


def test_strict_detects_pearson_ci_tampering(pearson_case, tmp_path):
    output, plan = pearson_case
    copy = fresh_copy(output, tmp_path)

    def mutate(analysis):
        analysis["effect_size"]["ci"]["low"] += 0.05

    tamper(copy, mutate)
    qa = verify(copy, plan, strict=True, expected=1)
    assert qa["status"] == "failed"
    assert "correlation.pearson.ci_low" in {row["check"] for row in qa["failures"]}


def test_advisory_difference_does_not_block_the_default_run(anova_case, tmp_path):
    output, plan = anova_case
    copy = fresh_copy(output, tmp_path)
    tamper(copy, lambda analysis: analysis["pairwise"][2].update({"p_adjusted": 0.0123}))
    qa = verify(copy, plan, strict=False, expected=0)
    assert qa["status"] == "passed_with_warnings"
    assert qa["failures"] == []
    audit = [row for row in qa["advisories"]
             if ".tukey:" in row["check"] and row["check"].endswith(".p_adjusted")]
    assert len(audit) == 1 and audit[0]["severity"] == "advisory"
    assert any("bootstrap" in entry["reason"].lower() for entry in qa["not_recomputed"])


def test_verify_is_idempotent(pearson_case, tmp_path):
    output, plan = pearson_case
    copy = fresh_copy(output, tmp_path)
    verify(copy, plan)
    first = (copy / "qa.json").read_bytes()
    verify(copy, plan)
    second = (copy / "qa.json").read_bytes()
    assert first == second
