#!/usr/bin/env python3
"""Independently recompute core results and validate artifacts/output contract."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


def close(actual, expected, tolerance=1e-9):
    if actual is None or expected is None:
        return actual == expected
    return math.isclose(float(actual), float(expected), rel_tol=tolerance, abs_tol=tolerance)


def check_record(checks, name, passed, actual=None, expected=None):
    checks.append({"check": name, "passed": bool(passed), "actual": actual, "expected": expected})


def verify_independent(result, spec, frame, checks):
    outcome, group = spec["outcome"], spec["group"]
    clean = frame[[outcome, group]].dropna().copy()
    clean[outcome] = pd.to_numeric(clean[outcome], errors="coerce")
    clean = clean.dropna(subset=[outcome])
    labels = result["groups"]
    arrays = [clean.loc[clean[group] == label, outcome].to_numpy(float) for label in labels]
    if len(arrays) == 2 and result.get("method") == "welch_t" and result.get("status") == "completed":
        x, y = arrays
        nx, ny = len(x), len(y)
        vx, vy = np.var(x, ddof=1), np.var(y, ddof=1)
        difference = np.mean(x) - np.mean(y)
        se2 = vx / nx + vy / ny
        t = difference / math.sqrt(se2)
        df = se2 ** 2 / ((vx / nx) ** 2 / (nx - 1) + (vy / ny) ** 2 / (ny - 1))
        p = 2 * stats.t.sf(abs(t), df)
        confidence = result["estimate"]["ci"]["confidence"]
        half = stats.t.ppf((1 + confidence) / 2, df) * math.sqrt(se2)
        check_record(checks, result["method"] + ".statistic", close(result["statistic"], t), result["statistic"], t)
        check_record(checks, result["method"] + ".df", close(result["df"], df), result["df"], df)
        check_record(checks, result["method"] + ".p_value", close(result["p_value"], p), result["p_value"], p)
        check_record(checks, result["method"] + ".mean_difference", close(result["estimate"]["value"], difference),
                     result["estimate"]["value"], difference)
        check_record(checks, result["method"] + ".ci_low", close(result["estimate"]["ci"]["low"], difference - half))
        check_record(checks, result["method"] + ".ci_high", close(result["estimate"]["ci"]["high"], difference + half))
    elif len(arrays) > 2 and result.get("method") == "anova" and result.get("status") == "completed":
        reference = stats.f_oneway(*arrays)
        check_record(checks, "anova.statistic", close(result["statistic"], reference.statistic))
        check_record(checks, "anova.p_value", close(result["p_value"], reference.pvalue))
    elif len(arrays) == 2 and result.get("method") == "student_t" and result.get("status") == "completed":
        reference = stats.ttest_ind(*arrays, equal_var=True)
        check_record(checks, "student_t.statistic", close(result["statistic"], reference.statistic))
        check_record(checks, "student_t.p_value", close(result["p_value"], reference.pvalue))
    elif len(arrays) == 2 and result.get("method") == "mannwhitney" and result.get("status") == "completed":
        reference = stats.mannwhitneyu(*arrays, alternative="two-sided", method="auto")
        check_record(checks, "mannwhitney.statistic", close(result["statistic"], reference.statistic))
        check_record(checks, "mannwhitney.p_value", close(result["p_value"], reference.pvalue))


def verify_paired(result, spec, frame, checks):
    if result.get("method") != "paired_t" or result.get("status") != "completed":
        return
    if spec.get("design") == "paired_long":
        verify_paired_long(result, spec, frame, checks)
        return
    if spec.get("design") != "paired_wide":
        return
    clean = frame[[spec["before"], spec["after"]]].dropna()
    before = pd.to_numeric(clean[spec["before"]], errors="coerce")
    after = pd.to_numeric(clean[spec["after"]], errors="coerce")
    valid = before.notna() & after.notna()
    differences = after[valid].to_numpy(float) - before[valid].to_numpy(float)
    n = len(differences)
    mean = np.mean(differences)
    sd = np.std(differences, ddof=1)
    t = mean / (sd / math.sqrt(n))
    p = 2 * stats.t.sf(abs(t), n - 1)
    check_record(checks, "paired_t.statistic", close(result["statistic"], t), result["statistic"], t)
    check_record(checks, "paired_t.p_value", close(result["p_value"], p), result["p_value"], p)
    check_record(checks, "paired_t.mean", close(result["estimate"]["value"], mean))


def verify_paired_long(result, spec, frame, checks):
    """Reconstruct subject-condition pairs and independently recompute paired-t QA."""
    outcome, group = spec["outcome"], spec["group"]
    subject = spec["subject_id"]
    before_label, after_label = spec["condition_before"], spec["condition_after"]
    clean = frame[[outcome, group, subject]].dropna().copy()
    clean[outcome] = pd.to_numeric(clean[outcome], errors="coerce")
    clean = clean.dropna(subset=[outcome])
    pair_counts = clean.groupby([subject, group], dropna=False).size()
    if (pair_counts > 1).any():
        check_record(checks, "paired_long.unique_subject_condition", False,
                     "duplicate subject-condition rows", "at most one row per subject-condition")
        return
    wide = clean.pivot(index=subject, columns=group, values=outcome)
    if before_label not in wide or after_label not in wide:
        check_record(checks, "paired_long.conditions_observed", False,
                     list(wide.columns), [before_label, after_label])
        return
    wide = wide[[before_label, after_label]].dropna()
    differences = wide[after_label].to_numpy(float) - wide[before_label].to_numpy(float)
    n = len(differences)
    mean = np.mean(differences)
    sd = np.std(differences, ddof=1)
    df = n - 1
    t = mean / (sd / math.sqrt(n))
    p = 2 * stats.t.sf(abs(t), df)
    confidence = result["estimate"]["ci"]["confidence"]
    half = stats.t.ppf((1 + confidence) / 2, df) * sd / math.sqrt(n)
    prefix = "paired_long."
    check_record(checks, prefix + "n_pairs", result.get("n_pairs") == n, result.get("n_pairs"), n)
    check_record(checks, prefix + "statistic", close(result["statistic"], t), result["statistic"], t)
    check_record(checks, prefix + "df", close(result["df"], df), result["df"], df)
    check_record(checks, prefix + "p_value", close(result["p_value"], p), result["p_value"], p)
    check_record(checks, prefix + "mean", close(result["estimate"]["value"], mean),
                 result["estimate"]["value"], mean)
    check_record(checks, prefix + "ci_low", close(result["estimate"]["ci"]["low"], mean - half),
                 result["estimate"]["ci"]["low"], mean - half)
    check_record(checks, prefix + "ci_high", close(result["estimate"]["ci"]["high"], mean + half),
                 result["estimate"]["ci"]["high"], mean + half)
    effect = result.get("effect_size") or {}
    check_record(checks, prefix + "effect_size", close(effect.get("value"), mean / sd),
                 effect.get("value"), mean / sd)
    check_record(checks, prefix + "direction", effect.get("direction") == "post minus pre",
                 effect.get("direction"), "post minus pre")


def verify_categorical(result, spec, frame, checks):
    if result.get("method") != "chi_square" or result.get("status") != "completed":
        return
    table = np.asarray(result["table"], int)
    reference = stats.chi2_contingency(table, correction=False)
    check_record(checks, "chi_square.statistic", close(result["statistic"], reference.statistic))
    check_record(checks, "chi_square.p_value", close(result["p_value"], reference.pvalue))
    check_record(checks, "chi_square.df", result.get("df") == reference.dof)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--plan", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8-sig"))
    result = json.loads((output / "result.json").read_text(encoding="utf-8"))
    checks = []
    check_record(checks, "case_id", result.get("case_id") == plan.get("case_id"), result.get("case_id"), plan.get("case_id"))
    check_record(checks, "required_contract_fields_resolved", not result.get("contract_gaps"), result.get("contract_gaps"), [])
    planning = result.get("planning") or {}
    check_record(checks, "plan_preflight_passed", planning.get("preflight_status") == "passed",
                 planning.get("preflight_status"), "passed")
    check_record(checks, "all_task_requirements_bound",
                 planning.get("task_requirements") == planning.get("bound_requirements"),
                 planning.get("bound_requirements"), planning.get("task_requirements"))
    specs = {spec["id"]: spec for spec in plan.get("analyses", [])}
    for analysis_id, analysis in result.get("analyses", {}).items():
        spec = specs.get(analysis_id)
        if not spec or analysis.get("status") == "failed":
            continue
        cleaned = output / "cleaned" / (spec["dataset"] + ".csv")
        check_record(checks, analysis_id + ".cleaned_exists", cleaned.is_file())
        if not cleaned.is_file():
            continue
        frame = pd.read_csv(cleaned)
        if spec["type"] == "group_comparison" and spec.get("design") == "independent":
            verify_independent(analysis, spec, frame, checks)
        elif spec["type"] == "group_comparison":
            verify_paired(analysis, spec, frame, checks)
        elif spec["type"] == "categorical_association":
            verify_categorical(analysis, spec, frame, checks)
        if analysis.get("table"):
            check_record(checks, analysis_id + ".table_exists", (output / analysis["table"]).is_file())
    for artifact in result.get("artifacts", {}).get("cleaned_data", []):
        check_record(checks, "artifact:" + artifact, (output / artifact).is_file())
    if result.get("artifacts", {}).get("report"):
        check_record(checks, "report_exists", (output / result["artifacts"]["report"]).is_file())
    for key in ("plan_review", "task_contract"):
        relative = result.get("artifacts", {}).get(key)
        check_record(checks, key + "_exists", bool(relative) and (output / relative).is_file(), relative)
    failures = [check for check in checks if not check["passed"]]
    qa = {"status": "passed" if not failures else "failed", "checks": checks,
          "failures": failures, "note": "Structural and selected independent numerical recomputation; not proof of study-design validity."}
    (output / "qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": qa["status"], "checks": len(checks), "failures": len(failures)}, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
