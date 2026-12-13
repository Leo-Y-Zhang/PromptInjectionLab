import math

import numpy as np

from pilab import stats as S


def test_prop_ci_brackets_the_mean_and_is_reproducible():
    x = np.array([1] * 30 + [0] * 70)
    lo, hi = S.prop_ci(x, B=2000, seed=1)
    assert lo < 0.30 < hi
    assert (lo, hi) == S.prop_ci(x, B=2000, seed=1)
    assert 0.20 < lo and hi < 0.40


def test_prop_ci_degenerate():
    assert S.prop_ci(np.zeros(50), B=500, seed=2) == (0.0, 0.0)
    assert S.prop_ci(np.ones(50), B=500, seed=2) == (1.0, 1.0)


def test_paired_diff_ci_detects_a_real_drop():
    rng = np.random.default_rng(0)
    a = (rng.random(400) < 0.9).astype(int)
    b = a.copy()
    b[:120] = 0  # at most 120 fewer detections
    d, lo, hi = S.paired_diff_ci(b, a, B=2000, seed=3)
    assert d < 0 and hi < 0


def test_paired_diff_ci_null_contains_zero():
    rng = np.random.default_rng(1)
    a = (rng.random(300) < 0.5).astype(int)
    d, lo, hi = S.paired_diff_ci(a, a, B=1000, seed=4)
    assert d == 0 and lo == 0 and hi == 0


def test_unit_means_averages_within_units():
    units = ["p1", "p1", "p2", "p2", "p2"]
    vals = [1, 0, 1, 1, 1]
    keys, means = S.unit_means(units, vals)
    assert list(keys) == ["p1", "p2"]
    assert np.allclose(means, [0.5, 1.0])


def test_mcnemar_exact_matches_binomial():
    a = np.array([1] * 10 + [0] * 2 + [1] * 50)
    b = np.array([0] * 10 + [1] * 2 + [1] * 50)
    p = S.mcnemar_exact(a, b)
    expected = 2 * sum(math.comb(12, k) for k in range(0, 3)) / 2 ** 12
    assert abs(p - expected) < 1e-12
    assert S.mcnemar_exact(a, a) == 1.0


def test_holm_adjustment():
    adj = S.holm([0.01, 0.04, 0.03])
    assert np.allclose(adj, [0.03, 0.06, 0.06])
