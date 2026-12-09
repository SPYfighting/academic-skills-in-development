import math
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from stats_methods import categorical, independent_groups, paired


def test_welch_hand_recalculation():
    x = np.array([1., 2., 3., 4.])
    y = np.array([3., 4., 5., 6.])
    result = independent_groups([x, y], ["A", "B"], requested="welch_t", pairwise=False, unit="mm")
    expected_t = -2 / math.sqrt(2 * (5 / 3) / 4)
    assert result["estimate"]["value"] == -2
    assert result["statistic"] == pytest.approx(expected_t)
    assert result["df"] == 6
    assert result["p_value"] == pytest.approx(2 * stats.t.sf(abs(expected_t), 6))
    assert result["effect_size"]["value"] == pytest.approx(-2 / math.sqrt(5 / 3) * (1 - 3 / 23))


def test_explicit_method_has_priority_over_auto_diagnostics():
    x = np.array([1., 1., 1., 1., 2., 20.])
    y = np.array([2., 2., 2., 2., 3., 22.])
    result = independent_groups([x, y], ["skewed_A", "skewed_B"], requested="student_t", pairwise=False, unit="u")
    assert result["method"] == "student_t"
    assert "Explicit task/plan" in result["selection_reason"]
    assert result["statistic"] == pytest.approx(stats.ttest_ind(x, y, equal_var=True).statistic)


def test_three_groups_anova_effect_ci_and_tukey():
    arrays = [np.array([1., 2., 3., 4., 5.]), np.array([2., 3., 4., 5., 6.]), np.array([5., 6., 7., 8., 9.])]
    result = independent_groups(arrays, ["A", "B", "C"], requested="auto", bootstrap_samples=150, unit="cm")
    assert result["method"] == "anova"
    assert result["p_value"] == pytest.approx(stats.f_oneway(*arrays).pvalue)
    assert result["effect_size"]["name"] == "eta_squared"
    assert result["effect_size"]["ci"]["low"] is not None
    assert len(result["pairwise"]) == 3
    assert all(row["p_adjusted"] is not None and row["ci"]["low"] is not None for row in result["pairwise"])


def test_kruskal_and_holm_pairwise():
    arrays = [np.array([1., 1., 1., 2., 20.]), np.array([2., 2., 2., 3., 25.]), np.array([4., 4., 5., 5., 40.])]
    result = independent_groups(arrays, ["A", "B", "C"], requested="kruskal", bootstrap_samples=100)
    assert result["method"] == "kruskal"
    assert result["effect_size"]["name"] == "epsilon_squared"
    assert len(result["pairwise"]) == 3
    assert all(row["adjustment"].startswith("Holm") for row in result["pairwise"])


def test_paired_t_direction_and_ci():
    before = np.array([1., 2., 3., 4., 5., 6.])
    after = np.array([2., 3., 3., 5., 7., 8.])
    result = paired(before, after, requested="paired_t", unit="s")
    reference = stats.ttest_rel(after, before)
    assert result["statistic"] == pytest.approx(reference.statistic)
    assert result["p_value"] == pytest.approx(reference.pvalue)
    assert result["estimate"]["value"] == pytest.approx(np.mean(after - before))
    assert result["effect_size"]["name"] == "cohen_dz"
    assert result["effect_size"]["ci"]["low"] is not None


def test_paired_wilcoxon_explicit_and_effect_ci():
    before = np.array([1., 2., 4., 5., 8., 9., 10.])
    after = np.array([2., 1., 6., 7., 7., 12., 13.])
    result = paired(before, after, requested="wilcoxon", bootstrap_samples=150, unit="score")
    assert result["method"] == "wilcoxon"
    assert result["p_value"] == pytest.approx(stats.wilcoxon(after, before, zero_method="wilcox", method="auto").pvalue)
    assert result["effect_size"]["name"] == "matched_rank_biserial"
    assert result["effect_size"]["ci"]["low"] is not None


def test_categorical_auto_fisher_and_effects():
    result = categorical(np.array([[1, 9], [8, 2]]), bootstrap_samples=150)
    assert result["method"] == "fisher_exact"
    assert result["p_value"] == pytest.approx(stats.fisher_exact([[1, 9], [8, 2]]).pvalue)
    assert result["effect_size"]["name"] == "cramers_v"
    assert result["effect_size"]["ci"]["low"] is not None
    assert result["estimate"]["name"] == "conditional_odds_ratio"
    assert result["estimate"]["ci"]["low"] is not None


def test_small_zero_variance_honest_degradation():
    result = independent_groups([np.array([1., 1.]), np.array([2., 2.])], ["A", "B"], requested="auto", unit=None)
    assert result["status"] == "limited"
    assert result["p_value"] is None
    assert result["statistic"] is None
    assert result["effect_size"]["value"] is None
    assert result["estimate"]["value"] == -1
    assert "unit is unconfirmed" in result["interpretation"]


def test_all_zero_paired_differences_not_estimable():
    result = paired(np.ones(5), np.ones(5), requested="wilcoxon")
    assert result["status"] == "limited"
    assert result["p_value"] is None
    assert result["effect_size"]["value"] is None
