#!/usr/bin/env python3
"""Independently recompute core results and validate artifacts/output contract."""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.multitest import multipletests

ERROR = "error"
ADVISORY = "advisory"
# statsmodels' Tukey table stores p-values and CI bounds rounded to 4 decimals;
# a 1e-9 comparison against the unrounded recomputation is a guaranteed false failure.
REPORT_TOLERANCE = 5.01e-5

NOT_RECOMPUTED = [
    {"quantity": "effect_size.ci for Hedges g, eta squared, epsilon squared, Cohen dz, "
                 "matched rank-biserial, Spearman rho and Cramer V",
     "reason": "Produced by stats_methods' own bootstrap / noncentral-t routine with the same seed and "
               "resample count that analyze.py used; recomputing here would be a same-code same-seed "
               "tautology and would roughly double QA runtime."},
    {"quantity": "estimate.ci for the Mann-Whitney Hodges-Lehmann shift",
     "reason": "Bootstrap interval built by stats_methods.bootstrap_ci(seed+1); same-code same-seed "
               "recomputation confirms only that the code is deterministic, not that the interval is right."},
    {"quantity": "pairwise rank-biserial CI inside the Holm family",
     "reason": "Mann-Whitney bootstrap interval; same-code same-seed recomputation is self-confirming."},
    {"quantity": "conditional odds-ratio CI for 2x2 tables",
     "reason": "Exact conditional CI delegated to statsmodels.stats.contingency; outside this change's scope."},
    {"quantity": "welch_anova omnibus statistic, df and p-value",
     "reason": "statsmodels.stats.oneway.anova_oneway(use_var='unequal', welch_correction=True) is the same "
               "library call analyze.py makes; repeating it would not be independent evidence."},
]


def plain(value):
    """Convert NumPy scalars and non-finite floats into strict-JSON values."""
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def close(actual, expected, tolerance=1e-9):
    if actual is None or expected is None:
        return actual == expected
    try:
        return math.isclose(float(actual), float(expected), rel_tol=tolerance, abs_tol=tolerance)
    except (TypeError, ValueError):
        return actual == expected


def check_record(checks, name, passed, actual=None, expected=None, severity=ERROR):
    checks.append({"check": name, "severity": severity, "passed": bool(passed),
                   "actual": plain(actual), "expected": plain(expected)})


def label_key(value):
    """Canonical group label: 1, 1.0, Int64(1) and "1" all map to "1"."""
    if value is None:
        return None
    if isinstance(value, str):
        return value
    if isinstance(value, (bool, np.bool_)):
        return str(bool(value))
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if math.isfinite(number) and number.is_integer():
        return str(int(number))
    return str(value)


def group_arrays(frame, column, labels, outcome):
    """Subset the cleaned frame with label-type-agnostic group keys.

    The cleaned CSV may store the grouping column as int64 (e.g. Wine cultivar)
    while result.json stores string labels, so a raw == comparison silently
    matches zero rows and makes downstream tests crash or return NaN.
    """
    keys = frame[column].map(label_key)
    arrays = []
    for label in labels:
        mask = keys == label_key(label)
        if not mask.any():
            numeric_column = pd.to_numeric(frame[column], errors="coerce")
            try:
                numeric_label = float(label)
            except (TypeError, ValueError):
                numeric_label = None
            if numeric_label is not None:
                mask = numeric_column == numeric_label
        arrays.append(frame.loc[mask, outcome].to_numpy(float))
    return arrays


def verify_group_sizes(checks, prefix, labels, arrays, descriptives):
    sizes = [int(len(array)) for array in arrays]
    check_record(checks, prefix + "groups_resolved",
                 len(arrays) >= 2 and all(size > 0 for size in sizes), sizes,
                 "every declared group resolves to at least one row")
    if len(descriptives) == len(arrays):
        for label, array, descriptive in zip(labels, arrays, descriptives):
            check_record(checks, prefix + "n:" + str(label),
                         descriptive.get("n") == len(array), descriptive.get("n"), len(array))
    else:
        check_record(checks, prefix + "descriptives", False, len(descriptives), len(arrays))
    return sizes


def verify_independent(result, spec, frame, checks):
    outcome, group = spec["outcome"], spec["group"]
    clean = frame[[outcome, group]].dropna().copy()
    clean[outcome] = pd.to_numeric(clean[outcome], errors="coerce")
    clean = clean.dropna(subset=[outcome])
    method = result.get("method") or "independent"
    prefix = method + "."
    labels = [str(label) for label in result.get("groups") or []]
    arrays = group_arrays(clean, group, labels, outcome)
    verify_group_sizes(checks, prefix, labels, arrays, result.get("descriptives") or [])
    if result.get("status") != "completed" or len(arrays) < 2 or any(len(a) == 0 for a in arrays):
        return
    if len(arrays) == 2 and method == "welch_t":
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
        check_record(checks, prefix + "statistic", close(result["statistic"], t), result["statistic"], t)
        check_record(checks, prefix + "df", close(result["df"], df), result["df"], df)
        check_record(checks, prefix + "p_value", close(result["p_value"], p), result["p_value"], p)
        check_record(checks, prefix + "mean_difference", close(result["estimate"]["value"], difference),
                     result["estimate"]["value"], difference)
        check_record(checks, prefix + "ci_low", close(result["estimate"]["ci"]["low"], difference - half),
                     result["estimate"]["ci"]["low"], difference - half)
        check_record(checks, prefix + "ci_high", close(result["estimate"]["ci"]["high"], difference + half),
                     result["estimate"]["ci"]["high"], difference + half)
    elif len(arrays) == 2 and method == "student_t":
        x, y = arrays
        nx, ny = len(x), len(y)
        df = nx + ny - 2
        vx, vy = np.var(x, ddof=1), np.var(y, ddof=1)
        pooled2 = ((nx - 1) * vx + (ny - 1) * vy) / df
        difference = np.mean(x) - np.mean(y)
        se = math.sqrt(pooled2 * (1 / nx + 1 / ny))
        t = difference / se
        p = 2 * stats.t.sf(abs(t), df)
        confidence = result["estimate"]["ci"]["confidence"]
        half = stats.t.ppf((1 + confidence) / 2, df) * se
        check_record(checks, prefix + "statistic", close(result["statistic"], t), result["statistic"], t)
        check_record(checks, prefix + "df", close(result["df"], df), result["df"], df)
        check_record(checks, prefix + "p_value", close(result["p_value"], p), result["p_value"], p)
        check_record(checks, prefix + "mean_difference", close(result["estimate"]["value"], difference),
                     result["estimate"]["value"], difference)
        check_record(checks, prefix + "ci_low", close(result["estimate"]["ci"]["low"], difference - half),
                     result["estimate"]["ci"]["low"], difference - half)
        check_record(checks, prefix + "ci_high", close(result["estimate"]["ci"]["high"], difference + half),
                     result["estimate"]["ci"]["high"], difference + half)
    elif len(arrays) == 2 and method == "mannwhitney":
        x, y = arrays
        reference = stats.mannwhitneyu(x, y, alternative="two-sided", method="auto")
        check_record(checks, prefix + "statistic", close(result["statistic"], reference.statistic),
                     result["statistic"], reference.statistic)
        check_record(checks, prefix + "p_value", close(result["p_value"], reference.pvalue),
                     result["p_value"], reference.pvalue)
        rank_biserial = 2 * reference.statistic / (len(x) * len(y)) - 1
        effect = result.get("effect_size") or {}
        check_record(checks, prefix + "effect_size", close(effect.get("value"), rank_biserial),
                     effect.get("value"), rank_biserial)
        if len(x) * len(y) <= 2_000_000:
            shift = float(np.median(np.subtract.outer(x, y)))
            estimate = result.get("estimate") or {}
            check_record(checks, prefix + "estimate", close(estimate.get("value"), shift),
                         estimate.get("value"), shift)
    elif len(arrays) > 2 and method == "anova":
        reference = stats.f_oneway(*arrays)
        check_record(checks, prefix + "statistic", close(result["statistic"], reference.statistic),
                     result["statistic"], reference.statistic)
        check_record(checks, prefix + "p_value", close(result["p_value"], reference.pvalue),
                     result["p_value"], reference.pvalue)
        k, n = len(arrays), sum(len(a) for a in arrays)
        all_values = np.concatenate(arrays)
        grand = np.mean(all_values)
        ss_between = sum(len(a) * (np.mean(a) - grand) ** 2 for a in arrays)
        ss_total = float(np.sum((all_values - grand) ** 2))
        ss_within = ss_total - ss_between
        df = result.get("df") or {}
        check_record(checks, prefix + "df_between", df.get("between") == k - 1, df.get("between"), k - 1)
        check_record(checks, prefix + "df_within", close(df.get("within"), n - k), df.get("within"), n - k)
        eta = ss_between / ss_total if ss_total > 0 else float("nan")
        omega = ((ss_between - (k - 1) * (ss_within / (n - k))) /
                 (ss_total + ss_within / (n - k))) if ss_total > 0 else float("nan")
        effect = result.get("effect_size") or {}
        check_record(checks, prefix + "eta_squared", close(effect.get("value"), eta),
                     effect.get("value"), eta)
        check_record(checks, prefix + "omega_squared", close(effect.get("omega_squared"), omega),
                     effect.get("omega_squared"), omega)
        verify_tukey_pairwise(result, arrays, labels, checks, prefix,
                              expect_pairwise=spec.get("pairwise", True) is not False)
    elif len(arrays) > 2 and method == "kruskal":
        reference = stats.kruskal(*arrays)
        k, n = len(arrays), sum(len(a) for a in arrays)
        check_record(checks, prefix + "statistic", close(result["statistic"], reference.statistic),
                     result["statistic"], reference.statistic)
        check_record(checks, prefix + "p_value", close(result["p_value"], reference.pvalue),
                     result["p_value"], reference.pvalue)
        check_record(checks, prefix + "df", result.get("df") == k - 1, result.get("df"), k - 1)
        epsilon = (reference.statistic - k + 1) / (n - k)
        effect = result.get("effect_size") or {}
        check_record(checks, prefix + "effect_size", close(effect.get("value"), epsilon),
                     effect.get("value"), epsilon)
        verify_kruskal_pairwise(result, arrays, labels, checks, prefix,
                                expect_pairwise=spec.get("pairwise", True) is not False)


def verify_tukey_pairwise(result, arrays, labels, checks, prefix, expect_pairwise=True):
    rows = result.get("pairwise") or []
    if not rows:
        if expect_pairwise:
            check_record(checks, prefix + "tukey_rows", False, 0, "at least one Tukey contrast")
        return
    values = np.concatenate(arrays)
    groups = np.concatenate([[label] * len(array) for label, array in zip(labels, arrays)])
    confidence = .95
    for row in rows:
        ci = row.get("ci") or {}
        if ci.get("confidence") is not None:
            confidence = ci["confidence"]
            break
    reference_table = None
    try:
        tukey = pairwise_tukeyhsd(values, groups, alpha=1 - confidence)
        # Unrounded results; result.json stores the table's 4-decimal values, so these
        # are compared with REPORT_TOLERANCE instead of the exact 1e-9 tolerance.
        labels_seen = [row[:2] for row in tukey._results_table.data[1:]]
        differences = np.asarray(tukey.meandiffs, float)
        p_values = np.asarray(tukey.pvalues, float)
        intervals = np.asarray(tukey.confint, float)
        rejects = np.asarray(tukey.reject, bool)
        reference_table = list(zip(labels_seen, differences, p_values,
                                   intervals[:, 0], intervals[:, 1], rejects))
    except Exception as exc:  # noqa: BLE001 - recorded as a failed check, never silent
        check_record(checks, prefix + "tukey_recomputed", False, type(exc).__name__ + ": " + str(exc),
                     "recomputed Tukey table")
    if reference_table is None:
        return
    check_record(checks, prefix + "tukey_rows", len(rows) == len(reference_table),
                 len(rows), len(reference_table))
    if len(rows) != len(reference_table):
        return
    for row, reference in zip(rows, reference_table):
        (g1, g2), difference, p_adjusted, low, high, reject = reference
        contrast = f"{g2} - {g1}"
        name = prefix + "tukey:" + contrast
        ci = row.get("ci") or {}
        check_record(checks, name + ".contrast", row.get("contrast") == contrast,
                     row.get("contrast"), contrast)
        check_record(checks, name + ".estimate",
                     close(row.get("estimate"), difference, REPORT_TOLERANCE),
                     row.get("estimate"), difference, ADVISORY)
        check_record(checks, name + ".p_adjusted",
                     close(row.get("p_adjusted"), p_adjusted, REPORT_TOLERANCE),
                     row.get("p_adjusted"), p_adjusted, ADVISORY)
        check_record(checks, name + ".ci_low",
                     close(ci.get("low"), low, REPORT_TOLERANCE), ci.get("low"), low, ADVISORY)
        check_record(checks, name + ".ci_high",
                     close(ci.get("high"), high, REPORT_TOLERANCE), ci.get("high"), high, ADVISORY)
        check_record(checks, name + ".reject", bool(row.get("reject")) == bool(reject),
                     row.get("reject"), bool(reject), ADVISORY)


def verify_kruskal_pairwise(result, arrays, labels, checks, prefix, expect_pairwise=True):
    rows = result.get("pairwise") or []
    pairs = list(itertools.combinations(range(len(arrays)), 2))
    if not rows:
        if expect_pairwise:
            check_record(checks, prefix + "pairwise_rows", False, 0, len(pairs))
        return
    check_record(checks, prefix + "pairwise_rows", len(rows) == len(pairs), len(rows), len(pairs))
    if len(rows) != len(pairs):
        return
    raw_p_values = []
    for (i, j), row in zip(pairs, rows):
        x, y = arrays[i], arrays[j]
        contrast = f"{labels[i]} - {labels[j]}"
        name = prefix + "pairwise:" + contrast
        check_record(checks, name + ".contrast", row.get("contrast") == contrast,
                     row.get("contrast"), contrast)
        reference = stats.mannwhitneyu(x, y, alternative="two-sided", method="auto")
        check_record(checks, name + ".statistic", close(row.get("statistic"), reference.statistic),
                     row.get("statistic"), reference.statistic)
        check_record(checks, name + ".p_raw", close(row.get("p_raw"), reference.pvalue),
                     row.get("p_raw"), reference.pvalue)
        rank_biserial = 2 * reference.statistic / (len(x) * len(y)) - 1
        effect = row.get("effect_size") or {}
        check_record(checks, name + ".effect_size", close(effect.get("value"), rank_biserial),
                     effect.get("value"), rank_biserial)
        if len(x) * len(y) <= 2_000_000:
            shift = float(np.median(np.subtract.outer(x, y)))
            estimate = row.get("estimate") or {}
            check_record(checks, name + ".estimate", close(estimate.get("value"), shift),
                         estimate.get("value"), shift)
        raw_p_values.append(reference.pvalue)
    adjusted = multipletests(raw_p_values, method="holm")[1]
    for (i, j), row, p_adjusted in zip(pairs, rows, adjusted):
        name = prefix + "pairwise:" + f"{labels[i]} - {labels[j]}" + ".p_adjusted"
        check_record(checks, name, close(row.get("p_adjusted"), p_adjusted),
                     row.get("p_adjusted"), p_adjusted)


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
    df = n - 1
    t = mean / (sd / math.sqrt(n))
    p = 2 * stats.t.sf(abs(t), df)
    confidence = result["estimate"]["ci"]["confidence"]
    half = stats.t.ppf((1 + confidence) / 2, df) * sd / math.sqrt(n)
    prefix = "paired_t."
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


def verify_paired_long(result, spec, frame, checks):
    """Reconstruct subject-condition pairs and independently recompute paired-t QA."""
    outcome, group = spec["outcome"], spec["group"]
    subject = spec["subject_id"]
    before_label, after_label = spec["condition_before"], spec["condition_after"]
    clean = frame[[outcome, group, subject]].dropna().copy()
    clean[outcome] = pd.to_numeric(clean[outcome], errors="coerce")
    clean = clean.dropna(subset=[outcome])
    clean[group] = clean[group].map(label_key)
    before_key, after_key = label_key(before_label), label_key(after_label)
    pair_counts = clean.groupby([subject, group], dropna=False).size()
    if (pair_counts > 1).any():
        check_record(checks, "paired_long.unique_subject_condition", False,
                     "duplicate subject-condition rows", "at most one row per subject-condition")
        return
    wide = clean.pivot(index=subject, columns=group, values=outcome)
    if before_key not in wide or after_key not in wide:
        check_record(checks, "paired_long.conditions_observed", False,
                     list(wide.columns), [before_label, after_label])
        return
    wide = wide[[before_key, after_key]].dropna()
    differences = wide[after_key].to_numpy(float) - wide[before_key].to_numpy(float)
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


def verify_correlation(result, spec, frame, checks):
    if result.get("status") != "completed":
        return
    x, y = spec["x"], spec["y"]
    clean = frame[[x, y]].dropna().copy()
    clean[x] = pd.to_numeric(clean[x], errors="coerce")
    clean[y] = pd.to_numeric(clean[y], errors="coerce")
    clean = clean.dropna(subset=[x, y])
    xs, ys = clean[x].to_numpy(float), clean[y].to_numpy(float)
    method = result.get("method")
    prefix = "correlation." + str(method) + "."
    check_record(checks, prefix + "n", result.get("n") == len(xs), result.get("n"), len(xs))
    check_record(checks, prefix + "df", result.get("df") == len(xs) - 2, result.get("df"), len(xs) - 2)
    if method == "pearson":
        reference = stats.pearsonr(xs, ys)
        confidence = (result.get("effect_size") or {}).get("ci", {}).get("confidence", .95)
        interval = reference.confidence_interval(confidence_level=confidence)
        check_record(checks, prefix + "statistic", close(result.get("statistic"), reference.statistic),
                     result.get("statistic"), reference.statistic)
        check_record(checks, prefix + "p_value", close(result.get("p_value"), reference.pvalue),
                     result.get("p_value"), reference.pvalue)
        ci = (result.get("effect_size") or {}).get("ci") or {}
        check_record(checks, prefix + "ci_low", close(ci.get("low"), interval.low), ci.get("low"), interval.low)
        check_record(checks, prefix + "ci_high", close(ci.get("high"), interval.high), ci.get("high"), interval.high)
    elif method == "spearman":
        reference = stats.spearmanr(xs, ys)
        check_record(checks, prefix + "statistic", close(result.get("statistic"), reference.statistic),
                     result.get("statistic"), reference.statistic)
        check_record(checks, prefix + "p_value", close(result.get("p_value"), reference.pvalue),
                     result.get("p_value"), reference.pvalue)


def verify_categorical(result, spec, frame, checks):
    if result.get("method") != "chi_square" or result.get("status") != "completed":
        return
    table = np.asarray(result["table"], int)
    reference = stats.chi2_contingency(table, correction=False)
    check_record(checks, "chi_square.n", result.get("n") == int(table.sum()),
                 result.get("n"), int(table.sum()))
    check_record(checks, "chi_square.statistic", close(result["statistic"], reference.statistic))
    check_record(checks, "chi_square.p_value", close(result["p_value"], reference.pvalue))
    check_record(checks, "chi_square.df", result.get("df") == reference.dof)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--strict", action="store_true",
                        help="Treat advisory checks as errors (for tamper-detection tests).")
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
        try:
            if spec["type"] == "group_comparison" and spec.get("design") == "independent":
                verify_independent(analysis, spec, frame, checks)
            elif spec["type"] == "group_comparison":
                verify_paired(analysis, spec, frame, checks)
            elif spec["type"] == "categorical_association":
                verify_categorical(analysis, spec, frame, checks)
            elif spec["type"] == "correlation":
                verify_correlation(analysis, spec, frame, checks)
        except Exception as exc:  # noqa: BLE001 - a crash must still produce qa.json
            check_record(checks, analysis_id + ".qa_exception", False,
                         type(exc).__name__ + ": " + str(exc), "no exception")
        if analysis.get("table"):
            check_record(checks, analysis_id + ".table_exists", (output / analysis["table"]).is_file())
    for artifact in result.get("artifacts", {}).get("cleaned_data", []):
        check_record(checks, "artifact:" + artifact, (output / artifact).is_file())
    if result.get("artifacts", {}).get("report"):
        check_record(checks, "report_exists", (output / result["artifacts"]["report"]).is_file())
    for key in ("plan_review", "task_contract"):
        relative = result.get("artifacts", {}).get(key)
        check_record(checks, key + "_exists", bool(relative) and (output / relative).is_file(), relative)
    failures = [check for check in checks
                if not check["passed"] and (check["severity"] == ERROR or args.strict)]
    advisories = [check for check in checks if not check["passed"] and check["severity"] == ADVISORY]
    status = "failed" if failures else ("passed_with_warnings" if advisories else "passed")
    qa = {"status": status, "strict": bool(args.strict), "checks": checks,
          "failures": failures, "advisories": advisories,
          "not_recomputed": NOT_RECOMPUTED,
          "note": "Structural and selected independent numerical recomputation; advisory rows cover values that "
                  "are rounded in result.json or may drift across library versions; not proof of study-design validity."}
    (output / "qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": qa["status"], "checks": len(checks),
                      "failures": len(failures), "advisories": len(advisories)}, ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
