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


def verify_categorical(result, spec, frame, checks):
    if result.get("method") != "chi_square" or result.get("status") != "completed":
        return
    table = np.asarray(result["table"], int)
    reference = stats.chi2_contingency(table, correction=False)
    check_record(checks, "chi_square.statistic", close(result["statistic"], reference.statistic))
    check_record(checks, "chi_square.p_value", close(result["p_value"], reference.pvalue))
    check_record(checks, "chi_square.df", result.get("df") == reference.dof)


def expected_interpretation_directions(analysis):
    if analysis.get("status") == "failed":
        return {"estimate": "not_estimable", "effect_size": "not_estimable"}
    kind = analysis.get("type")
    effect = analysis.get("effect_size") or {}
    estimate = analysis.get("estimate") or {}
    estimate_direction = "not_applicable"
    effect_direction = effect.get("direction") or "not_applicable"
    if kind == "independent_groups":
        groups = analysis.get("groups") or []
        if len(groups) == 2:
            estimate_direction = f"{groups[0]} minus {groups[1]}; group order is explicit"
        else:
            estimate_direction = "No single omnibus direction; use each exported pairwise contrast label"
            effect_direction = effect.get("direction") or "Nonnegative omnibus effect; no group-direction claim"
    elif kind == "paired":
        estimate_direction = "after minus before"
        if effect and not effect.get("direction"):
            effect_direction = "Positive values indicate after-minus-before differences in the stated direction"
    elif kind == "correlation":
        value = effect.get("value")
        method = analysis.get("method")
        if value is None:
            effect_direction = "not_estimable"
        elif value > 0:
            effect_direction = f"Positive {method}: larger x tends to accompany larger y"
        elif value < 0:
            effect_direction = f"Negative {method}: larger x tends to accompany smaller y"
        else:
            effect_direction = f"Zero observed {method}; no directional association observed"
    elif kind == "categorical":
        estimate_direction = "Uses the exported contingency-table row/column order; no endpoint valence is inferred"
        effect_direction = "Cramer's V is nonnegative and has no directional interpretation"
    if estimate and "name" in estimate and estimate_direction == "not_applicable":
        estimate_direction = "See the exported estimate name and design; no endpoint valence is inferred"
    if effect and effect.get("value") is not None and effect_direction == "not_applicable":
        effect_direction = "See the effect-size definition; no endpoint valence is inferred"
    return {"estimate": estimate_direction, "effect_size": effect_direction}


def verify_interpretation(output, analysis_id, analysis, checks):
    prefix = analysis_id + ".interpretation."
    record = analysis.get("interpretation_record")
    check_record(checks, prefix + "exists", isinstance(record, dict))
    if not isinstance(record, dict):
        return
    for key in ("type", "status", "method", "statistic", "df", "p_value", "estimate", "effect_size", "additional_effect", "warnings"):
        expected = analysis.get(key) if key != "warnings" else (analysis.get("warnings") or [])
        check_record(checks, prefix + key, record.get(key) == expected, record.get(key), expected)
    check_record(checks, prefix + "analysis_id", record.get("analysis_id") == analysis_id,
                 record.get("analysis_id"), analysis_id)
    check_record(checks, prefix + "source", record.get("source_analysis") == f"analysis/{analysis_id}.json")
    check_record(checks, prefix + "direction", record.get("direction") == expected_interpretation_directions(analysis),
                 record.get("direction"), expected_interpretation_directions(analysis))
    units = record.get("units") or {}
    estimate = analysis.get("estimate") or {}
    effect = analysis.get("effect_size") or {}
    check_record(checks, prefix + "estimate_unit", units.get("estimate") == estimate.get("unit")
                 if analysis.get("type") not in ("descriptive", "correlation", "categorical") and analysis.get("status") != "failed" else True,
                 units.get("estimate"), estimate.get("unit"))
    check_record(checks, prefix + "effect_unit", units.get("effect_size") == ("dimensionless" if effect else "not_applicable")
                 if analysis.get("status") != "failed" else units.get("effect_size") == "not_available_after_failure",
                 units.get("effect_size"))
    check_record(checks, prefix + "narrative", isinstance(record.get("narrative"), str) and bool(record.get("narrative").strip()))
    expected_confidence = 0.95
    for container in (analysis.get("estimate"), analysis.get("effect_size")):
        if isinstance(container, dict) and isinstance(container.get("ci"), dict):
            candidate = container["ci"].get("confidence")
            if isinstance(candidate, (int, float)) and 0 < candidate < 1:
                expected_confidence = float(candidate)
                break
    confidence = record.get("confidence")
    check_record(checks, prefix + "confidence", close(confidence, expected_confidence), confidence, expected_confidence)
    p_info = record.get("p_value_interpretation") or {}
    p = analysis.get("p_value")
    expected_category = ("not_applicable" if analysis.get("type") == "descriptive" else "not_estimable") if p is None else (
        "below_alpha" if p < 1 - expected_confidence else "at_or_above_alpha")
    check_record(checks, prefix + "p_category", p_info.get("category") == expected_category,
                 p_info.get("category"), expected_category)
    check_record(checks, prefix + "alpha", close(p_info.get("alpha"), 1 - expected_confidence), p_info.get("alpha"), 1 - expected_confidence)
    disk_path = output / "analysis" / (analysis_id + ".json")
    check_record(checks, prefix + "analysis_file_exists", disk_path.is_file())
    if disk_path.is_file():
        disk = json.loads(disk_path.read_text(encoding="utf-8"))
        check_record(checks, prefix + "analysis_file_same_card", disk.get("interpretation_record") == record)
    report_path = output / "report.md"
    check_record(checks, prefix + "in_report", report_path.is_file() and record["narrative"] in report_path.read_text(encoding="utf-8"))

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
        verify_interpretation(output, analysis_id, analysis, checks)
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
    index_relative = result.get("artifacts", {}).get("interpretation_index")
    index_path = output / index_relative if index_relative else output / "analysis" / "interpretation_index.json"
    check_record(checks, "interpretation_index_exists", index_relative == "analysis/interpretation_index.json" and index_path.is_file(), index_relative)
    if index_path.is_file():
        index = json.loads(index_path.read_text(encoding="utf-8"))
        expected_index = {analysis_id: analysis.get("interpretation_record")
                          for analysis_id, analysis in result.get("analyses", {}).items()}
        check_record(checks, "interpretation_index_matches_result", index == expected_index)
    for artifact in result.get("artifacts", {}).get("cleaned_data", []):
        check_record(checks, "artifact:" + artifact, (output / artifact).is_file())
    if result.get("artifacts", {}).get("report"):
        check_record(checks, "report_exists", (output / result["artifacts"]["report"]).is_file())
    for key in ("plan_review", "task_contract"):
        relative = result.get("artifacts", {}).get(key)
        check_record(checks, key + "_exists", bool(relative) and (output / relative).is_file(), relative)
    failures = [check for check in checks if not check["passed"]]
    qa = {"status": "passed" if not failures else "failed", "checks": checks,
          "failures": failures, "note": "Structural, per-analysis interpretation-binding and selected independent numerical recomputation; not proof of study-design validity."}
    (output / "qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": qa["status"], "checks": len(checks), "failures": len(failures)}, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
