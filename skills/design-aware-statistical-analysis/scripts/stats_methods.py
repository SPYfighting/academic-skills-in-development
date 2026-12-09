#!/usr/bin/env python3
"""Design-aware statistical primitives. No case-specific answers are stored here."""
from __future__ import annotations

import itertools
import math
from typing import Callable, Sequence

import numpy as np
from scipy import optimize, stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.oneway import anova_oneway


def number(x):
    """Convert NumPy scalars and non-finite values to strict JSON values."""
    if x is None:
        return None
    try:
        value = float(x)
    except (TypeError, ValueError):
        return x
    return value if math.isfinite(value) else None


def interval(low, high, confidence=0.95, method=None):
    return {"low": number(low), "high": number(high),
            "confidence": confidence, "method": method}


def describe(values, confidence=0.95):
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if not n:
        return {"n": 0, "mean": None, "sd": None, "median": None,
                "q1": None, "q3": None, "min": None, "max": None,
                "skewness": None, "mean_ci": interval(None, None, confidence, "not estimable")}
    mean = float(np.mean(x))
    sd = float(np.std(x, ddof=1)) if n > 1 else None
    if n > 2 and sd is not None and sd > 0:
        skew = number(stats.skew(x, bias=False))
    else:
        skew = None
    if n > 1 and sd is not None:
        se = sd / math.sqrt(n)
        half = float(stats.t.ppf((1 + confidence) / 2, n - 1)) * se
        mean_ci = interval(mean - half, mean + half, confidence, "Student t mean CI")
    else:
        mean_ci = interval(None, None, confidence, "requires n >= 2")
    return {"n": n, "mean": number(mean), "sd": number(sd),
            "median": number(np.median(x)), "q1": number(np.quantile(x, .25)),
            "q3": number(np.quantile(x, .75)), "min": number(np.min(x)),
            "max": number(np.max(x)), "skewness": skew, "mean_ci": mean_ci}


def normality(values):
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 3:
        return {"status": "not_estimable", "reason": "Shapiro-Wilk requires n >= 3", "n": len(x)}
    if np.all(x == x[0]):
        return {"status": "not_estimable", "reason": "constant sample", "n": len(x)}
    if len(x) > 5000:
        return {"status": "not_estimable", "reason": "Shapiro-Wilk limited to n <= 5000", "n": len(x)}
    result = stats.shapiro(x)
    return {"status": "computed", "n": len(x), "W": number(result.statistic),
            "p_value": number(result.pvalue)}


def variance_test(arrays):
    if any(len(x) < 2 for x in arrays) or any(np.all(x == x[0]) for x in arrays):
        return {"status": "not_estimable",
                "reason": "Levene test needs nonconstant groups with n >= 2; inspect group variances"}
    result = stats.levene(*arrays, center="median")
    return {"status": "computed", "statistic": number(result.statistic),
            "p_value": number(result.pvalue), "center": "median"}


def bootstrap_ci(function: Callable, arrays: Sequence[np.ndarray], confidence: float,
                 seed: int, samples: int, paired=False):
    """Percentile bootstrap; failed/degenerate resamples are counted, not hidden."""
    arrays = [np.asarray(a, dtype=float) for a in arrays]
    if samples <= 0 or any(len(a) == 0 for a in arrays):
        return interval(None, None, confidence, "bootstrap unavailable"), 0
    rng = np.random.default_rng(seed)
    estimates = []
    for _ in range(samples):
        try:
            if paired:
                idx = rng.integers(0, len(arrays[0]), len(arrays[0]))
                resampled = [a[idx] for a in arrays]
            else:
                resampled = [a[rng.integers(0, len(a), len(a))] for a in arrays]
            value = float(function(*resampled))
            if math.isfinite(value):
                estimates.append(value)
        except (ValueError, FloatingPointError, ZeroDivisionError):
            pass
    if len(estimates) < max(20, samples // 2):
        return interval(None, None, confidence,
                        f"bootstrap unavailable ({len(estimates)}/{samples} valid resamples)"), len(estimates)
    alpha = (1 - confidence) / 2
    lo, hi = np.quantile(estimates, [alpha, 1 - alpha])
    return interval(lo, hi, confidence,
                    f"percentile bootstrap; {len(estimates)}/{samples} valid resamples; seed={seed}"), len(estimates)


def _ncp_interval(t_observed, df, confidence):
    """Invert the noncentral-t CDF for an effect-size confidence interval."""
    if not all(math.isfinite(v) for v in (t_observed, df)) or df <= 0:
        return (None, None)
    alpha = 1 - confidence

    def root(target):
        def f(ncp):
            return stats.nct.cdf(t_observed, df, ncp) - target
        bound = max(10.0, abs(t_observed) * 3 + 10)
        for _ in range(8):
            try:
                return optimize.brentq(f, -bound, bound)
            except ValueError:
                bound *= 2
        return None

    return root(1 - alpha / 2), root(alpha / 2)


def independent_effect(x, y, confidence=0.95):
    """Hedges g (first minus second) with approximate noncentral-t CI."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    nx, ny = len(x), len(y)
    if nx < 2 or ny < 2:
        return {"name": "hedges_g", "value": None,
                "ci": interval(None, None, confidence, "requires n >= 2 per group"),
                "direction": "first group minus second group"}
    vx, vy = np.var(x, ddof=1), np.var(y, ddof=1)
    df = nx + ny - 2
    pooled = math.sqrt(((nx - 1) * vx + (ny - 1) * vy) / df)
    if pooled == 0:
        return {"name": "hedges_g", "value": None,
                "ci": interval(None, None, confidence, "undefined for zero pooled variance"),
                "direction": "first group minus second group"}
    d = (np.mean(x) - np.mean(y)) / pooled
    correction = 1 - 3 / (4 * df - 1)
    g = correction * d
    t_pooled = d / math.sqrt(1 / nx + 1 / ny)
    low_ncp, high_ncp = _ncp_interval(t_pooled, df, confidence)
    scale = math.sqrt(1 / nx + 1 / ny) * correction
    ci = interval(None if low_ncp is None else low_ncp * scale,
                  None if high_ncp is None else high_ncp * scale,
                  confidence, "approximate noncentral-t interval for Hedges g")
    return {"name": "hedges_g", "value": number(g), "ci": ci,
            "direction": "first group minus second group"}


def _welch(x, y, confidence):
    nx, ny = len(x), len(y)
    vx, vy = np.var(x, ddof=1), np.var(y, ddof=1)
    diff = float(np.mean(x) - np.mean(y))
    if vx + vy == 0:
        return {"status": "limited", "statistic": None, "df": None, "p_value": None,
                "estimate": {"name": "mean_difference", "value": number(diff),
                             "unit": "outcome_unit", "ci": interval(diff, diff, confidence,
                             "zero within-group variance; no sampling-error inference")},
                "effect_size": independent_effect(x, y, confidence),
                "warnings": ["Both groups have zero variance; t statistic and p-value are not estimable."]}
    se2 = vx / nx + vy / ny
    se = math.sqrt(se2)
    df = se2 ** 2 / ((vx / nx) ** 2 / (nx - 1) + (vy / ny) ** 2 / (ny - 1))
    result = stats.ttest_ind(x, y, equal_var=False)
    half = stats.t.ppf((1 + confidence) / 2, df) * se
    return {"status": "completed", "statistic": number(result.statistic),
            "df": number(df), "p_value": number(result.pvalue),
            "estimate": {"name": "mean_difference", "value": number(diff), "unit": "outcome_unit",
                         "ci": interval(diff - half, diff + half, confidence, "Welch-Satterthwaite")},
            "effect_size": independent_effect(x, y, confidence), "warnings": []}


def _student(x, y, confidence):
    nx, ny = len(x), len(y)
    vx, vy = np.var(x, ddof=1), np.var(y, ddof=1)
    df = nx + ny - 2
    diff = float(np.mean(x) - np.mean(y))
    pooled2 = ((nx - 1) * vx + (ny - 1) * vy) / df
    if pooled2 == 0:
        return {"status": "limited", "statistic": None, "df": df, "p_value": None,
                "estimate": {"name": "mean_difference", "value": number(diff), "unit": "outcome_unit",
                             "ci": interval(diff, diff, confidence, "zero pooled variance")},
                "effect_size": independent_effect(x, y, confidence),
                "warnings": ["Zero pooled variance; t statistic and p-value are not estimable."]}
    se = math.sqrt(pooled2 * (1 / nx + 1 / ny))
    result = stats.ttest_ind(x, y, equal_var=True)
    half = stats.t.ppf((1 + confidence) / 2, df) * se
    return {"status": "completed", "statistic": number(result.statistic), "df": df,
            "p_value": number(result.pvalue),
            "estimate": {"name": "mean_difference", "value": number(diff), "unit": "outcome_unit",
                         "ci": interval(diff - half, diff + half, confidence, "pooled-variance Student t")},
            "effect_size": independent_effect(x, y, confidence), "warnings": []}


def rank_biserial(x, y):
    u = stats.mannwhitneyu(x, y, alternative="two-sided").statistic
    return 2 * u / (len(x) * len(y)) - 1


def hodges_lehmann(x, y):
    return float(np.median(np.subtract.outer(x, y)))


def _mannwhitney(x, y, confidence, seed, bootstrap_samples):
    result = stats.mannwhitneyu(x, y, alternative="two-sided", method="auto")
    effect = {"name": "rank_biserial", "value": number(rank_biserial(x, y)),
              "direction": "P(first > second) - P(first < second); ties contribute zero"}
    effect["ci"], _ = bootstrap_ci(rank_biserial, [x, y], confidence, seed, bootstrap_samples)
    shift_ci, _ = bootstrap_ci(hodges_lehmann, [x, y], confidence, seed + 1, bootstrap_samples)
    return {"status": "completed", "statistic": number(result.statistic), "df": None,
            "p_value": number(result.pvalue),
            "estimate": {"name": "hodges_lehmann_pairwise_difference", "value": number(hodges_lehmann(x, y)),
                         "unit": "outcome_unit", "ci": shift_ci},
            "effect_size": effect,
            "warnings": ["Mann-Whitney tests distributions/stochastic ordering, not means; a median interpretation requires similar distribution shapes."]}


def two_group(x, y, method, confidence, seed, bootstrap_samples):
    if len(x) < 2 or len(y) < 2:
        return {"status": "limited", "method": method, "statistic": None, "df": None, "p_value": None,
                "estimate": {"name": "mean_difference", "value": number(np.mean(x) - np.mean(y)),
                             "unit": "outcome_unit", "ci": interval(None, None, confidence, "n < 2 in a group")},
                "effect_size": independent_effect(x, y, confidence),
                "warnings": ["At least two observations per group are required for the supported two-group inference."]}
    if method == "welch_t":
        out = _welch(x, y, confidence)
    elif method == "student_t":
        out = _student(x, y, confidence)
    elif method == "mannwhitney":
        out = _mannwhitney(x, y, confidence, seed, bootstrap_samples)
    else:
        raise ValueError("Unsupported two-group method: " + str(method))
    out["method"] = method
    return out


def choose_independent(arrays, method, measurement_level, normality_results, levene_result):
    if method != "auto":
        return method, "Explicit task/plan method retained; diagnostics are reported and never used to silently override it."
    if measurement_level == "ordinal":
        return ("mannwhitney" if len(arrays) == 2 else "kruskal"), "Auto: ordinal outcome; rank-based method selected."
    small_nonnormal = any(r.get("status") == "computed" and r.get("n", 0) < 30 and
                          (r.get("p_value") or 0) < .01 for r in normality_results)
    very_skewed_small = any(len(a) < 50 and describe(a).get("skewness") is not None and
                            abs(describe(a)["skewness"]) > 2 for a in arrays)
    if small_nonnormal or very_skewed_small:
        return ("mannwhitney" if len(arrays) == 2 else "kruskal"), "Auto: marked non-normality/skew in a small sample; rank-based sensitivity analysis selected."
    if len(arrays) == 2:
        return "welch_t", "Auto: continuous outcome; Welch t-test is the default without an equal-variance requirement."
    if levene_result.get("status") == "computed" and (levene_result.get("p_value") or 0) < .05:
        return "welch_anova", "Auto: Levene p < 0.05; Welch one-way ANOVA selected."
    return "anova", "Auto: continuous outcome and no detected variance heterogeneity; one-way ANOVA selected."


def _global_effect(name, function, arrays, confidence, seed, samples):
    value = number(function(*arrays))
    ci, _ = bootstrap_ci(lambda *args: function(*args), arrays, confidence, seed, samples)
    return {"name": name, "value": value, "ci": ci}


def independent_groups(arrays, labels, requested="auto", measurement_level="continuous",
                       confidence=.95, seed=20261209, bootstrap_samples=1000,
                       pairwise=True, unit=None):
    arrays = [np.asarray(a, dtype=float) for a in arrays]
    labels = [str(x) for x in labels]
    normal = [normality(a) for a in arrays]
    levene = variance_test(arrays)
    method, reason = choose_independent(arrays, requested, measurement_level, normal, levene)
    out = {"type": "independent_groups", "requested_method": requested, "method": method,
           "selection_reason": reason, "groups": labels, "unit": unit,
           "descriptives": [dict(group=g, **describe(a, confidence)) for g, a in zip(labels, arrays)],
           "diagnostics": {"normality": [dict(group=g, **r) for g, r in zip(labels, normal)],
                           "levene": levene,
                           "group_variances": [number(np.var(a, ddof=1)) if len(a) > 1 else None for a in arrays]},
           "warnings": [], "pairwise": []}
    if len(arrays) < 2:
        raise ValueError("At least two non-empty groups are required")
    if len(arrays) == 2:
        out.update(two_group(arrays[0], arrays[1], method, confidence, seed, bootstrap_samples))
        out["estimate"]["unit"] = unit
    elif any(len(a) < 2 for a in arrays):
        out.update({"status": "limited", "statistic": None, "df": None, "p_value": None,
                    "effect_size": {"name": None, "value": None,
                                    "ci": interval(None, None, confidence, "n < 2 in a group")}})
        out["warnings"].append("Omnibus inference requires at least two observations in every group.")
    else:
        all_values = np.concatenate(arrays)
        grand = np.mean(all_values)
        ss_between = sum(len(a) * (np.mean(a) - grand) ** 2 for a in arrays)
        ss_total = sum((all_values - grand) ** 2)
        ss_within = ss_total - ss_between
        k, n = len(arrays), len(all_values)

        def eta(*args):
            joined = np.concatenate(args)
            center = np.mean(joined)
            total = sum((joined - center) ** 2)
            between = sum(len(a) * (np.mean(a) - center) ** 2 for a in args)
            return between / total if total > 0 else float("nan")

        if method in ("anova", "welch_anova"):
            use_var = "equal" if method == "anova" else "unequal"
            result = anova_oneway(arrays, use_var=use_var, welch_correction=True)
            if ss_within == 0:
                out.update({"status": "limited", "statistic": None, "p_value": None,
                            "df": {"between": k - 1, "within": n - k}})
                out["warnings"].append("Zero within-group variance; ANOVA p-value is not estimable.")
            else:
                out.update({"status": "completed", "statistic": number(result.statistic),
                            "p_value": number(result.pvalue),
                            "df": {"between": k - 1, "within": number(result.df[1])}})
            omega = (ss_between - (k - 1) * (ss_within / (n - k))) / (ss_total + ss_within / (n - k)) if ss_total > 0 else None
            out["effect_size"] = _global_effect("eta_squared", eta, arrays, confidence, seed, bootstrap_samples)
            out["effect_size"]["omega_squared"] = number(omega)
            if method == "welch_anova":
                out["effect_size"]["ci"]["method"] += "; eta is descriptive for unequal-variance model"
        elif method == "kruskal":
            if all(np.all(a == a[0]) for a in arrays) and len(np.unique(all_values)) == 1:
                out.update({"status": "limited", "statistic": None, "p_value": None, "df": k - 1})
                out["warnings"].append("All observations are identical; Kruskal-Wallis test is not estimable.")
            else:
                result = stats.kruskal(*arrays)
                out.update({"status": "completed", "statistic": number(result.statistic),
                            "p_value": number(result.pvalue), "df": k - 1})

                def epsilon(*args):
                    h = stats.kruskal(*args).statistic
                    return (h - len(args) + 1) / (sum(len(a) for a in args) - len(args))

                out["effect_size"] = _global_effect("epsilon_squared", epsilon, arrays, confidence, seed, bootstrap_samples)
        else:
            raise ValueError("Unsupported multi-group method: " + str(method))
        if pairwise and out.get("status") == "completed":
            if method == "anova":
                values = np.concatenate(arrays)
                groups = np.concatenate([[label] * len(a) for label, a in zip(labels, arrays)])
                tukey = pairwise_tukeyhsd(values, groups, alpha=1 - confidence)
                for row in tukey._results_table.data[1:]:
                    g1, g2, diff, padj, low, high, reject = row
                    i, j = labels.index(str(g1)), labels.index(str(g2))
                    out["pairwise"].append({"contrast": f"{g2} - {g1}", "method": "tukey_hsd",
                        "estimate": number(diff), "ci": interval(low, high, confidence, "Tukey HSD simultaneous CI"),
                        "p_raw": None, "p_adjusted": number(padj), "adjustment": "Tukey HSD",
                        "reject": bool(reject), "effect_size": independent_effect(arrays[j], arrays[i], confidence)})
            else:
                pair_method = "welch_t" if method in ("anova", "welch_anova") else "mannwhitney"
                raw = []
                for i, j in itertools.combinations(range(k), 2):
                    pair = two_group(arrays[i], arrays[j], pair_method, confidence,
                                     seed + i * 101 + j, bootstrap_samples)
                    pair.update({"contrast": f"{labels[i]} - {labels[j]}", "p_raw": pair.get("p_value")})
                    pair.pop("p_value", None)
                    raw.append(pair)
                pvals = [p["p_raw"] for p in raw if p.get("p_raw") is not None]
                adjusted = iter(multipletests(pvals, method="holm")[1]) if pvals else iter([])
                for pair in raw:
                    pair["p_adjusted"] = number(next(adjusted)) if pair.get("p_raw") is not None else None
                    pair["adjustment"] = "Holm across all pairwise comparisons"
                out["pairwise"] = raw
    out["interpretation"] = interpret_result(out, confidence)
    return out


def paired_effect(differences, confidence):
    d = np.asarray(differences, float)
    n = len(d)
    sd = np.std(d, ddof=1) if n > 1 else None
    if not sd:
        return {"name": "cohen_dz", "value": None,
                "ci": interval(None, None, confidence, "undefined for zero variance or n < 2"),
                "direction": "post minus pre"}
    value = np.mean(d) / sd
    t = value * math.sqrt(n)
    lo, hi = _ncp_interval(t, n - 1, confidence)
    return {"name": "cohen_dz", "value": number(value),
            "ci": interval(None if lo is None else lo / math.sqrt(n),
                           None if hi is None else hi / math.sqrt(n), confidence,
                           "noncentral-t interval for Cohen dz"), "direction": "post minus pre"}


def matched_rank_biserial(d):
    d = np.asarray(d, float)
    nonzero = d[d != 0]
    if not len(nonzero):
        return float("nan")
    ranks = stats.rankdata(np.abs(nonzero))
    return float((ranks[nonzero > 0].sum() - ranks[nonzero < 0].sum()) / ranks.sum())


def paired(values_before, values_after, requested="auto", measurement_level="continuous",
           confidence=.95, seed=20261209, bootstrap_samples=1000, unit=None):
    before, after = np.asarray(values_before, float), np.asarray(values_after, float)
    d = after - before
    normal = normality(d)
    if requested == "auto":
        if measurement_level == "ordinal" or (len(d) < 30 and normal.get("status") == "computed" and
                                             (normal.get("p_value") or 0) < .01):
            method = "wilcoxon"
            reason = "Auto: ordinal outcome or marked non-normal paired differences in a small sample."
        else:
            method = "paired_t"
            reason = "Auto: paired t-test on within-pair post-minus-pre differences."
    else:
        method = requested
        reason = "Explicit task/plan method retained; diagnostics do not silently override it."
    out = {"type": "paired", "requested_method": requested, "method": method,
           "selection_reason": reason, "n_pairs": len(d), "unit": unit,
           "descriptives": {"before": describe(before, confidence), "after": describe(after, confidence),
                            "difference_after_minus_before": describe(d, confidence)},
           "diagnostics": {"difference_normality": normal, "zero_differences": int(np.sum(d == 0))},
           "warnings": []}
    if len(d) < 2:
        out.update({"status": "limited", "statistic": None, "p_value": None,
                    "effect_size": paired_effect(d, confidence),
                    "warnings": ["At least two complete pairs are required."]})
    elif method == "paired_t":
        diff = float(np.mean(d))
        sd = float(np.std(d, ddof=1))
        if sd == 0:
            out.update({"status": "limited", "statistic": None, "df": len(d) - 1, "p_value": None,
                        "estimate": {"name": "mean_paired_difference", "value": number(diff), "unit": unit,
                                     "ci": interval(diff, diff, confidence, "zero difference variance")},
                        "effect_size": paired_effect(d, confidence),
                        "warnings": ["Paired differences have zero variance; t statistic and p-value are not estimable."]})
        else:
            result = stats.ttest_rel(after, before)
            se = sd / math.sqrt(len(d))
            half = stats.t.ppf((1 + confidence) / 2, len(d) - 1) * se
            out.update({"status": "completed", "statistic": number(result.statistic), "df": len(d) - 1,
                        "p_value": number(result.pvalue),
                        "estimate": {"name": "mean_paired_difference", "value": number(diff), "unit": unit,
                                     "ci": interval(diff - half, diff + half, confidence, "paired Student t")},
                        "effect_size": paired_effect(d, confidence)})
    elif method == "wilcoxon":
        nonzero = d[d != 0]
        if not len(nonzero):
            out.update({"status": "limited", "statistic": None, "p_value": None,
                        "effect_size": {"name": "matched_rank_biserial", "value": None,
                                        "ci": interval(None, None, confidence, "all differences zero")},
                        "warnings": ["All paired differences are zero; Wilcoxon test is not estimable."]})
        else:
            result = stats.wilcoxon(after, before, zero_method="wilcox", method="auto")
            effect = {"name": "matched_rank_biserial", "value": number(matched_rank_biserial(d)),
                      "direction": "positive ranks minus negative ranks over total ranks"}
            effect["ci"], _ = bootstrap_ci(matched_rank_biserial, [d], confidence, seed, bootstrap_samples, paired=True)
            out.update({"status": "completed", "statistic": number(result.statistic), "df": None,
                        "p_value": number(result.pvalue), "effect_size": effect,
                        "estimate": {"name": "median_paired_difference", "value": number(np.median(d)), "unit": unit,
                                     "ci": bootstrap_ci(lambda z: np.median(z), [d], confidence,
                                                        seed + 1, bootstrap_samples, paired=True)[0]},
                        "warnings": ["Zero differences were omitted by zero_method='wilcox'; count is reported."]})
    else:
        raise ValueError("Unsupported paired method: " + str(method))
    out["interpretation"] = interpret_result(out, confidence)
    return out


def cramers_v(table):
    table = np.asarray(table, float)
    n = table.sum()
    if n == 0 or min(table.shape) < 2:
        return float("nan")
    chi2 = stats.chi2_contingency(table, correction=False).statistic
    return math.sqrt((chi2 / n) / (min(table.shape) - 1))


def categorical(table, requested="auto", confidence=.95, seed=20261209, bootstrap_samples=1000):
    table = np.asarray(table, dtype=int)
    if table.ndim != 2 or np.any(table < 0) or table.sum() == 0:
        raise ValueError("Contingency table must be a non-empty 2-D nonnegative count table")
    chi = stats.chi2_contingency(table, correction=False)
    expected = chi.expected_freq
    small_expected = float(np.mean(expected < 5))
    if requested == "auto":
        method = "fisher_exact" if table.shape == (2, 2) and np.any(expected < 5) else "chi_square"
        reason = "Auto: Fisher exact for 2x2 with expected count < 5; otherwise Pearson chi-square."
    else:
        method = requested
        reason = "Explicit task/plan method retained; expected-count diagnostics are still reported."
    out = {"type": "categorical", "requested_method": requested, "method": method,
           "selection_reason": reason, "table": table.tolist(), "n": int(table.sum()),
           "diagnostics": {"expected_counts": expected.tolist(),
                           "minimum_expected": number(expected.min()),
                           "fraction_expected_below_5": small_expected}, "warnings": []}
    effect = {"name": "cramers_v", "value": number(cramers_v(table))}
    # Resample observed cell counts as a multinomial table for a transparent percentile CI.
    rng = np.random.default_rng(seed)
    probabilities = (table / table.sum()).ravel()
    boot = []
    for _ in range(bootstrap_samples):
        resampled = rng.multinomial(table.sum(), probabilities).reshape(table.shape)
        value = cramers_v(resampled)
        if math.isfinite(value):
            boot.append(value)
    if len(boot) >= max(20, bootstrap_samples // 2):
        alpha = (1 - confidence) / 2
        effect["ci"] = interval(*np.quantile(boot, [alpha, 1 - alpha]), confidence,
                                f"multinomial percentile bootstrap; seed={seed}")
    else:
        effect["ci"] = interval(None, None, confidence, "bootstrap unavailable")
    out["effect_size"] = effect
    if method == "chi_square":
        out.update({"status": "completed", "statistic": number(chi.statistic), "df": int(chi.dof),
                    "p_value": number(chi.pvalue)})
        if small_expected > .2:
            out["warnings"].append("More than 20% of expected counts are < 5; chi-square approximation may be unreliable.")
        if table.shape == (2, 2):
            odds = stats.contingency.odds_ratio(table, kind="conditional")
            try:
                ci = odds.confidence_interval(confidence_level=confidence)
                odds_ci = interval(ci.low, ci.high, confidence, "conditional exact odds-ratio CI")
            except ValueError:
                odds_ci = interval(None, None, confidence, "conditional exact CI unavailable for zero-margin table")
            out["additional_effect"] = {"name": "conditional_odds_ratio", "value": number(odds.statistic),
                                        "ci": odds_ci}
    elif method == "fisher_exact":
        if table.shape != (2, 2):
            raise ValueError("Fisher exact in this pipeline supports only 2x2 tables")
        result = stats.fisher_exact(table, alternative="two-sided")
        odds = stats.contingency.odds_ratio(table, kind="conditional")
        try:
            ci = odds.confidence_interval(confidence_level=confidence)
            odds_ci = interval(ci.low, ci.high, confidence, "conditional exact odds-ratio CI")
        except ValueError:
            odds_ci = interval(None, None, confidence, "conditional exact CI unavailable")
        out.update({"status": "completed", "statistic": number(odds.statistic), "df": None,
                    "p_value": number(result.pvalue),
                    "estimate": {"name": "conditional_odds_ratio", "value": number(odds.statistic), "ci": odds_ci}})
    else:
        raise ValueError("Unsupported categorical method: " + str(method))
    out["interpretation"] = interpret_result(out, confidence)
    return out


def correlation(x, y, requested="auto", measurement_level="continuous", confidence=.95,
                seed=20261209, bootstrap_samples=1000, unit_x=None, unit_y=None):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3:
        return {"type": "correlation", "status": "limited", "method": requested, "n": len(x),
                "warnings": ["Correlation requires at least three complete pairs."],
                "effect_size": {"name": None, "value": None, "ci": interval(None, None, confidence, "n < 3")}}
    if requested == "auto":
        method = "spearman" if measurement_level == "ordinal" else "pearson"
        reason = "Auto: Spearman for ordinal data; otherwise Pearson."
    else:
        method, reason = requested, "Explicit task/plan method retained."
    if np.std(x) == 0 or np.std(y) == 0:
        return {"type": "correlation", "status": "limited", "method": method, "n": len(x),
                "selection_reason": reason, "statistic": None, "p_value": None,
                "effect_size": {"name": method, "value": None,
                                "ci": interval(None, None, confidence, "zero variance")},
                "warnings": ["Correlation is undefined when either variable has zero variance."]}
    if method == "pearson":
        result = stats.pearsonr(x, y)
        ci_obj = result.confidence_interval(confidence_level=confidence)
        ci = interval(ci_obj.low, ci_obj.high, confidence, "Fisher z transformation")
    elif method == "spearman":
        result = stats.spearmanr(x, y)
        ci, _ = bootstrap_ci(lambda a, b: stats.spearmanr(a, b).statistic, [x, y], confidence,
                             seed, bootstrap_samples, paired=True)
    else:
        raise ValueError("Unsupported correlation method: " + str(method))
    out = {"type": "correlation", "status": "completed", "method": method, "requested_method": requested,
           "selection_reason": reason, "n": len(x), "units": {"x": unit_x, "y": unit_y},
           "statistic": number(result.statistic), "df": len(x) - 2, "p_value": number(result.pvalue),
           "effect_size": {"name": "pearson_r" if method == "pearson" else "spearman_rho",
                           "value": number(result.statistic), "ci": ci}, "warnings": []}
    out["interpretation"] = interpret_result(out, confidence)
    return out


def interpret_result(result, confidence=.95):
    """Conservative numerical summary; deliberately no causal or equivalence claim."""
    if result.get("status") != "completed":
        warnings = result.get("warnings") or ["The requested inference is not estimable."]
        text = "Limited result: " + " ".join(warnings)
        if result.get("unit") is None and result.get("type") in ("paired", "independent_groups"):
            text += " The outcome unit is unconfirmed; domain interpretation is limited."
        return text
    p = result.get("p_value")
    method = result.get("method")
    effect = result.get("effect_size") or {}
    est = result.get("estimate") or {}
    chunks = [f"Method: {method}; p={p:.6g}." if p is not None else f"Method: {method}; p is unavailable."]
    if est.get("value") is not None:
        ci = est.get("ci") or {}
        unit = est.get("unit") or "unit not confirmed"
        chunks.append(f"{est.get('name')}={est['value']:.6g} {unit} "
                      f"({confidence:.0%} CI [{number(ci.get('low'))}, {number(ci.get('high'))}]).")
    if effect.get("value") is not None:
        ci = effect.get("ci") or {}
        chunks.append(f"{effect.get('name')}={effect['value']:.6g} "
                      f"({confidence:.0%} CI [{number(ci.get('low'))}, {number(ci.get('high'))}]).")
    if p is not None and p >= .05:
        chunks.append("This does not establish equivalence or absence of an effect.")
    else:
        chunks.append("Statistical evidence alone does not establish practical importance.")
    if result.get("unit") is None and result.get("type") in ("paired", "independent_groups"):
        chunks.append("The outcome unit is unconfirmed; domain interpretation is limited.")
    chunks.append("Use association language unless the actual design supports causation.")
    return " ".join(chunks)
